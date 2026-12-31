import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError

from app.core.config import settings
from app.core.database import SessionDep
from app.core.exceptions import AppError
from app.features.events.schemas import SessionRead
from app.features.terminal import service
from app.features.terminal.dependencies import (
    create_ticket,
    local_dashboard,
    recorded_session,
    use_ticket,
)
from app.features.terminal.schemas import (
    Close,
    Error,
    Input,
    Resize,
    ServerMessage,
    Start,
    TerminalRead,
    TerminalResume,
    TerminalStart,
    Ticket,
    client_message,
)

router = APIRouter(prefix="/terminal", tags=["terminal"])
ws_router = APIRouter(prefix="/ws", tags=["terminal"])


@router.get("/dirs")
def list_dirs() -> list[str]:
    return [str(path) for path in settings.terminal_dirs]


@router.post(
    "/sessions", status_code=status.HTTP_201_CREATED, dependencies=[Depends(local_dashboard)]
)
async def start_session(session: SessionDep, body: TerminalStart) -> TerminalRead:
    """Runs `claude` in an allowed folder, in a new session."""
    return await service.start_session(session, body)


@router.get("/sessions/{session_id}")
async def get_terminal(recorded: Annotated[SessionRead, Depends(recorded_session)]) -> TerminalRead:
    return service.describe(recorded)


@router.post("/sessions/{session_id}/resume", dependencies=[Depends(local_dashboard)])
async def resume_session(
    recorded: Annotated[SessionRead, Depends(recorded_session)], body: TerminalResume
) -> TerminalRead:
    return await service.resume_session(recorded, force=body.force)


@router.post("/tickets", dependencies=[Depends(local_dashboard)])
async def create_terminal_ticket() -> Ticket:
    return Ticket(ticket=create_ticket())


async def _send_output(websocket: WebSocket, page: asyncio.Queue[ServerMessage]) -> None:
    while True:
        message = await page.get()
        await websocket.send_json(message.model_dump())


async def _receive(websocket: WebSocket, terminal: service.Terminal) -> None:
    while True:
        match client_message.validate_json(await websocket.receive_text()):
            case Input(data=data):
                await terminal.write(data)
            case Resize(cols=cols, rows=rows):
                terminal.resize(cols, rows)
            case Close():
                await terminal.close()


@ws_router.websocket("/terminal")
async def attach_terminal(websocket: WebSocket) -> None:
    """Shows the terminal of a session. See schemas.py for the messages."""
    try:
        local_dashboard(websocket)
    except AppError:
        await websocket.close(status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.accept()
    try:
        start = Start.model_validate_json(await websocket.receive_text())
        use_ticket(start.ticket)
        terminal = service.get_terminal(start.session_id)
    except WebSocketDisconnect:
        return
    except (AppError, ValidationError) as error:
        message = error.message if isinstance(error, AppError) else "Mensagem inválida"
        await websocket.send_json(Error(message=message).model_dump())
        await websocket.close(status.WS_1008_POLICY_VIOLATION)
        return

    terminal.resize(start.cols, start.rows)
    page = terminal.join()
    sender = asyncio.create_task(_send_output(websocket, page))
    try:
        await _receive(websocket, terminal)
    except WebSocketDisconnect:
        pass
    except ValidationError:
        await websocket.close(status.WS_1008_POLICY_VIOLATION)
    finally:
        sender.cancel()
        terminal.leave(page)
