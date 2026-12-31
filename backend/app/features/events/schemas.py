from datetime import datetime
from typing import Annotated, Any

from pydantic import Field

from app.shared.schemas import APISchema

ShortText = Annotated[str, Field(min_length=1, max_length=200)]


class HookEvent(APISchema):
    """What Claude Code sends to a hook. Unknown fields (tool output included) are dropped."""

    session_id: ShortText
    hook_event_name: ShortText
    cwd: Annotated[str, Field(min_length=1, max_length=4000)]
    transcript_path: str | None = None
    source: str | None = None
    model: str | None = None
    session_title: str | None = None
    prompt: str | None = None
    command_name: str | None = None
    tool_name: str | None = None
    tool_input: dict[str, Any] | None = None
    tool_use_id: str | None = None
    agent_id: str | None = None
    agent_type: str | None = None
    error: str | None = None


class EventRead(APISchema):
    id: int
    session_id: str
    type: str
    created_at: datetime
    tool_name: str | None
    tool_use_id: str | None
    agent_id: str | None
    agent_type: str | None
    item: str | None
    summary: str | None


class SessionRead(APISchema):
    id: str
    cwd: str
    title: str | None
    model: str | None
    started_at: datetime
    last_event_at: datetime
    ended_at: datetime | None
    is_active: bool
    is_working: bool
    # Running in a terminal of the dashboard
    has_terminal: bool = False
    # Stopped until the user answers a permission prompt or a question
    needs_answer: bool = False
    # What it asks, or the latest prompt or tool call while Claude works
    activity: EventRead | None = None


class Totals(APISchema):
    duration_seconds: float
    prompts: int
    tool_calls: int
    tool_errors: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    # Claude Code only reports it when the session closes
    cost_usd: float | None


class SessionStats(Totals):
    id: str
    cwd: str
    model: str | None
    started_at: datetime
    context_tokens: int | None


class ProjectStats(Totals):
    cwd: str
    sessions: int


class ToolStats(APISchema):
    name: str
    calls: int
    errors: int


class Stats(APISchema):
    retention_days: int
    projects: list[ProjectStats]
    sessions: list[SessionStats]
    tools: list[ToolStats]


class SessionDetail(APISchema):
    session: SessionRead
    stats: SessionStats
    tools: list[ToolStats]
