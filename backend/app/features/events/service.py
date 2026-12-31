import asyncio
import logging
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any, Literal, NamedTuple

from sqlalchemy import ColumnElement, and_, case, delete, exists, func, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.config import settings
from app.core.database import SessionFactory
from app.features.events.constants import ACTIVE_WINDOW_MINUTES
from app.features.events.models import Event, Session
from app.features.events.schemas import HookEvent
from app.features.events.usage import read_usage
from app.features.events.utils import make_title, redact, summarize_tool
from app.shared import live

logger = logging.getLogger(__name__)

TURN_END_EVENTS = ("Stop", "Interrupt", "SessionEnd")
# Tools that are themselves a question to the user
QUESTION_TOOLS = ("AskUserQuestion", "ExitPlanMode")


def _session_changes(hook: HookEvent, now: datetime) -> dict[str, Any]:
    """Columns of the session row this event sets."""
    changes: dict[str, Any] = {"last_event_at": now}
    if hook.model and hook.agent_id is None:
        changes["model"] = hook.model
    if hook.session_title:
        changes["title"] = make_title(hook.session_title)
    match hook.hook_event_name:
        case "SessionStart":
            changes["ended_at"] = None
            # Compacting happens mid-session, when Claude may be in a subfolder
            if hook.source != "compact":
                changes["cwd"] = hook.cwd
            # Not on every start: compacting happens mid-turn, and hooks run in parallel, so a
            # new session's start can arrive after its first prompt
            if hook.source == "resume":
                changes["is_working"] = False
        case "UserPromptSubmit" | "UserPromptExpansion":
            changes |= {"ended_at": None, "is_working": True}
        case "PreToolUse" if hook.agent_id is None:
            # Background subagents keep using tools after the main turn ends
            changes["is_working"] = True
        case "Stop" | "Interrupt":
            changes |= {"is_working": False, "turn_ended_at": now}
        case "SessionEnd":
            changes |= {"is_working": False, "turn_ended_at": now, "ended_at": now}
    return changes


def _item(hook: HookEvent) -> str | None:
    """Command typed by the user (expansion), skill Claude called (Skill tool) or agent started."""
    if hook.hook_event_name == "UserPromptExpansion":
        return hook.command_name
    if hook.hook_event_name == "PreToolUse" and hook.tool_name == "Skill":
        skill = (hook.tool_input or {}).get("skill")
        return skill.removeprefix("/") if isinstance(skill, str) else None
    if hook.hook_event_name == "SubagentStart":
        return hook.agent_type
    return None


def _summary(hook: HookEvent) -> str | None:
    if hook.error:
        return redact(hook.error)
    if hook.hook_event_name == "UserPromptSubmit" and hook.prompt:
        return redact(hook.prompt)
    return summarize_tool(hook.tool_name, hook.tool_input or {})


async def record(session: AsyncSession, hook: HookEvent) -> None:
    now = datetime.now(UTC)
    changes = _session_changes(hook, now)
    values = {"id": hook.session_id, "cwd": hook.cwd, "started_at": now, **changes}
    if hook.hook_event_name == "UserPromptSubmit" and hook.prompt and not hook.session_title:
        values["title"] = make_title(hook.prompt)
        changes["title"] = func.coalesce(Session.title, values["title"])
    await session.execute(
        insert(Session)
        .values(values)
        .on_conflict_do_update(index_elements=[Session.id], set_=changes)
    )
    session.add(
        Event(
            session_id=hook.session_id,
            type=hook.hook_event_name,
            created_at=now,
            tool_name=hook.tool_name,
            tool_use_id=hook.tool_use_id,
            agent_id=hook.agent_id,
            agent_type=hook.agent_type,
            item=_item(hook),
            summary=_summary(hook),
        )
    )
    await session.commit()
    live.publish()
    if hook.hook_event_name in TURN_END_EVENTS and hook.transcript_path:
        await _update_usage(session, hook.session_id, hook.transcript_path)


async def _update_usage(session: AsyncSession, session_id: str, transcript_path: str) -> None:
    usage = await asyncio.to_thread(read_usage, transcript_path)
    if usage is None:
        return
    values = asdict(usage)
    if usage.model is None:
        del values["model"]
    await session.execute(update(Session).where(Session.id == session_id).values(values))
    await session.commit()
    live.publish()


def _is_answered() -> ColumnElement[bool]:
    """Whether a later event shows that this request no longer waits for the user.

    Nothing tells when the user approves: an approved tool counts as waiting until it ends.
    """
    later = aliased(Event)
    same_agent = later.agent_id.is_not_distinct_from(Event.agent_id)
    # Permission requests have no tool_use_id
    same_call = and_(
        later.tool_name == Event.tool_name,
        later.summary.is_not_distinct_from(Event.summary),
    )
    return exists().where(
        later.session_id == Event.session_id,
        later.id > Event.id,
        or_(
            later.type.in_(("SessionStart", "UserPromptSubmit", "Interrupt", "SessionEnd")),
            and_(same_agent, later.type.in_(("PostToolBatch", "Stop", "SubagentStop"))),
            and_(
                same_agent,
                same_call,
                later.type.in_(("PostToolUse", "PostToolUseFailure", "PermissionDenied")),
            ),
        ),
    )


class SessionRow(NamedTuple):
    session: Session
    request: Event | None
    latest: Event | None


async def read_sessions(
    session: AsyncSession, *, session_id: str | None = None, limit: int = 1
) -> list[SessionRow]:
    """Sessions, latest first, each with what it asks the user and what it did last."""

    def last_event(*conditions: ColumnElement[bool]) -> type[Event]:
        query = (
            select(Event)
            .where(Event.session_id == Session.id, Session.ended_at.is_(None), *conditions)
            .order_by(Event.id.desc())
            .limit(1)
        )
        return aliased(Event, query.lateral())

    asks = or_(
        Event.type == "PermissionRequest",
        and_(Event.type == "PreToolUse", Event.tool_name.in_(QUESTION_TOOLS)),
    )
    request = last_event(asks, ~_is_answered())
    latest = last_event(Event.type.in_(("UserPromptSubmit", "PreToolUse")))
    query = (
        select(Session, request, latest)
        .select_from(Session)
        .outerjoin(request, true())
        .outerjoin(latest, true())
        .order_by(Session.last_event_at.desc())
        .limit(limit)
    )
    if session_id is not None:
        query = query.where(Session.id == session_id)
    return [SessionRow(*row) for row in await session.execute(query)]


async def get_session(session: AsyncSession, session_id: str) -> Session | None:
    return await session.get(Session, session_id)


async def create_session(session: AsyncSession, session_id: str, cwd: str) -> None:
    """For a session the dashboard starts: listed at once, even if the hooks are not installed."""
    now = datetime.now(UTC)
    await session.execute(
        insert(Session)
        .values(id=session_id, cwd=cwd, started_at=now, last_event_at=now)
        # Its first hook may have arrived already
        .on_conflict_do_nothing()
    )
    await session.commit()


async def delete_session(session: AsyncSession, session_id: str) -> None:
    await session.execute(delete(Session).where(Session.id == session_id))
    await session.commit()


async def end_session(session: AsyncSession, session_id: str) -> None:
    """For a process that ended without telling: SessionEnd does the same."""
    now = func.now()
    await session.execute(
        update(Session)
        .where(Session.id == session_id, Session.ended_at.is_(None))
        .values(is_working=False, turn_ended_at=now, ended_at=now)
    )
    await session.commit()


async def list_events(session: AsyncSession, *, session_id: str | None, limit: int) -> list[Event]:
    """Newest first."""
    # Batches only tell that a permission request was answered
    query = (
        select(Event).where(Event.type != "PostToolBatch").order_by(Event.id.desc()).limit(limit)
    )
    if session_id is not None:
        query = query.where(Event.session_id == session_id)
    return list(await session.scalars(query))


async def is_known_project(session: AsyncSession, cwd: str) -> bool:
    return bool(await session.scalar(select(select(Session.id).where(Session.cwd == cwd).exists())))


class ItemUsage(NamedTuple):
    name: str
    kind: Literal["skill", "command", "agent"]
    uses: int
    last_used_at: datetime
    in_use: bool


async def item_usage(
    session: AsyncSession, *, cwd: str | None, session_id: str | None
) -> list[ItemUsage]:
    """How often each skill, command or agent ran, and whether a session uses it now: in its
    current turn, or for an agent, until it stops."""
    active_since = func.now() - func.make_interval(0, 0, 0, 0, 0, ACTIVE_WINDOW_MINUTES)
    # Same rule as Session.is_active, in SQL
    in_current_turn = and_(
        Session.is_working,
        Session.last_event_at > active_since,
        or_(Session.turn_ended_at.is_(None), Event.created_at > Session.turn_ended_at),
    )
    is_agent = Event.type == "SubagentStart"
    stop = aliased(Event)
    # Background agents outlive the turn. A resumed one starts again with the same id
    agent_runs = and_(
        Session.ended_at.is_(None),
        Session.last_event_at > active_since,
        ~exists().where(
            stop.session_id == Event.session_id,
            stop.type == "SubagentStop",
            stop.agent_id == Event.agent_id,
            stop.id > Event.id,
        ),
    )
    is_command = func.bool_or(Event.type == "UserPromptExpansion")
    query = (
        select(
            Event.item,
            case((is_agent, "agent"), (is_command, "command"), else_="skill"),
            func.count(),
            func.max(Event.created_at),
            func.bool_or(case((is_agent, agent_runs), else_=in_current_turn)),
        )
        .join(Session)
        .where(Event.item.is_not(None))
        .group_by(Event.item, is_agent)
    )
    if cwd is not None:
        query = query.where(Session.cwd == cwd)
    if session_id is not None:
        query = query.where(Session.id == session_id)
    return [ItemUsage(*row) for row in await session.execute(query)]


async def purge(session: AsyncSession) -> None:
    """Delete sessions (and their events) with no activity within the retention period."""
    oldest = func.now() - func.make_interval(0, 0, 0, settings.retention_days)
    await session.execute(delete(Session).where(Session.last_event_at < oldest))
    await session.commit()


async def purge_daily() -> None:
    while True:
        try:
            async with SessionFactory() as session:
                await purge(session)
        except Exception:
            logger.exception("Could not delete old events")
        await asyncio.sleep(24 * 60 * 60)
