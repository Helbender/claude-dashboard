from sqlalchemy import ColumnElement, Subquery, func, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.features.events.models import Event, Session
from app.features.events.schemas import ProjectStats, SessionStats, Stats, ToolStats, Totals

MAX_SESSIONS = 50
MAX_TOOLS = 12


def _count(event_type: str) -> ColumnElement[int]:
    return func.count().filter(Event.type == event_type)


def _per_session(condition: ColumnElement[bool]) -> Subquery:
    return (
        select(
            Session.id,
            Session.cwd,
            Session.model,
            Session.started_at,
            Session.context_tokens,
            func.extract("epoch", Session.last_event_at - Session.started_at).label(
                "duration_seconds"
            ),
            _count("UserPromptSubmit").label("prompts"),
            _count("PreToolUse").label("tool_calls"),
            _count("PostToolUseFailure").label("tool_errors"),
            Session.input_tokens,
            Session.output_tokens,
            Session.cache_read_tokens,
            Session.cache_write_tokens,
            Session.cost_usd,
        )
        .outerjoin(Event)
        .where(condition)
        .group_by(Session.id)
        .subquery()
    )


async def _top_tools(session: AsyncSession, condition: ColumnElement[bool]) -> list[ToolStats]:
    calls = _count("PreToolUse")
    rows = await session.execute(
        select(
            Event.tool_name.label("name"),
            calls.label("calls"),
            _count("PostToolUseFailure").label("errors"),
        )
        .join(Session)
        .where(condition, Event.tool_name.is_not(None))
        .group_by(Event.tool_name)
        .having(calls > 0)
        .order_by(calls.desc(), Event.tool_name)
        .limit(MAX_TOOLS)
    )
    return [ToolStats.model_validate(row) for row in rows]


async def get_stats(session: AsyncSession, cwd: str | None) -> Stats:
    in_project = Session.cwd == cwd if cwd is not None else true()
    per_session = _per_session(in_project)
    columns = per_session.c
    projects = await session.execute(
        select(
            columns.cwd,
            func.count().label("sessions"),
            *(func.sum(columns[name]).label(name) for name in Totals.model_fields),
        )
        .group_by(columns.cwd)
        .order_by(func.sum(columns.tool_calls).desc(), columns.cwd)
    )
    sessions = await session.execute(
        select(per_session).order_by(columns.started_at.desc()).limit(MAX_SESSIONS)
    )
    return Stats(
        retention_days=settings.retention_days,
        projects=[ProjectStats.model_validate(row) for row in projects],
        sessions=[SessionStats.model_validate(row) for row in sessions],
        tools=await _top_tools(session, in_project),
    )


async def get_session_stats(
    session: AsyncSession, session_id: str
) -> tuple[SessionStats, list[ToolStats]]:
    this_session = Session.id == session_id
    row = (await session.execute(select(_per_session(this_session)))).one()
    return SessionStats.model_validate(row), await _top_tools(session, this_session)
