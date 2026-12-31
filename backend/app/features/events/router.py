import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, WebSocket, WebSocketDisconnect, status

from app.core.database import SessionDep
from app.core.origin import is_allowed_origin
from app.features.events import service, stats
from app.features.events.dependencies import valid_hook_token
from app.features.events.exceptions import SessionNotFound
from app.features.events.schemas import EventRead, HookEvent, SessionDetail, SessionRead, Stats
from app.features.events.service import SessionRow
from app.features.terminal import service as terminal_service
from app.shared import live

router = APIRouter(prefix="/events", tags=["events"])
ws_router = APIRouter(prefix="/ws", tags=["events"])


@router.post("", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(valid_hook_token)])
async def create_event(
    session: SessionDep, hook: HookEvent, x_dashboard_terminal: Annotated[str, Header()] = ""
) -> None:
    moved = terminal_service.moved_terminal(x_dashboard_terminal, hook)
    if moved:
        # Claude may be in a subfolder by now; the session still belongs to the terminal's
        hook.cwd = str(moved.cwd)
    await service.record(session, hook)
    if moved:
        moved.follow(hook.session_id)


def _read_session(found: SessionRow) -> SessionRead:
    row, request, latest = found
    has_terminal = row.id in terminal_service.running_sessions()
    # Its process runs, however long ago the last event was
    is_active = row.is_active or has_terminal
    activity = request or (latest if row.is_working else None)
    return SessionRead.model_validate(row).model_copy(
        update={
            "has_terminal": has_terminal,
            "is_active": is_active,
            "needs_answer": is_active and request is not None,
            "activity": EventRead.model_validate(activity) if is_active and activity else None,
        }
    )


@router.get("")
async def list_events(
    session: SessionDep,
    session_id: str | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
) -> list[EventRead]:
    events = await service.list_events(session, session_id=session_id, limit=limit)
    return [EventRead.model_validate(event) for event in events]


@router.get("/sessions")
async def list_sessions(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=500)] = 200
) -> list[SessionRead]:
    sessions = await service.read_sessions(session, limit=limit)
    return [_read_session(row) for row in sessions]


@router.get("/sessions/{session_id}")
async def get_session(session: SessionDep, session_id: str) -> SessionDetail:
    rows = await service.read_sessions(session, session_id=session_id)
    if not rows:
        raise SessionNotFound
    session_stats, tools = await stats.get_session_stats(session, session_id)
    return SessionDetail(session=_read_session(rows[0]), stats=session_stats, tools=tools)


@router.get("/stats")
async def get_stats(session: SessionDep, cwd: str | None = None) -> Stats:
    return await stats.get_stats(session, cwd)


@ws_router.websocket("/events")
async def watch_events(websocket: WebSocket) -> None:
    """Signals that something changed. Bursts are merged, so pages refetch all they show."""
    if not is_allowed_origin(websocket):
        await websocket.close(status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.accept()
    queue = live.subscribe()

    async def send_changes() -> None:
        while True:
            await queue.get()
            await websocket.send_text("changed")

    sender = asyncio.create_task(send_changes())
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        sender.cancel()
        live.unsubscribe(queue)
