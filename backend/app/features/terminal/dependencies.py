import secrets
import time
from uuid import UUID

from starlette.requests import HTTPConnection

from app.core.database import SessionDep
from app.core.origin import is_allowed_origin, is_loopback
from app.features.events import service as events_service
from app.features.events.exceptions import SessionNotFound
from app.features.events.schemas import SessionRead
from app.features.terminal.exceptions import TerminalForbidden

TICKET_SECONDS = 30
_tickets: dict[str, float] = {}


def local_dashboard(connection: HTTPConnection) -> None:
    if not (is_allowed_origin(connection) and is_loopback(connection)):
        raise TerminalForbidden


async def recorded_session(session: SessionDep, session_id: UUID) -> SessionRead:
    # A UUID, because it goes into the command line of `claude`
    row = await events_service.get_session(session, str(session_id))
    if row is None:
        raise SessionNotFound
    return SessionRead.model_validate(row)


def create_ticket() -> str:
    """One use, short-lived: opens one terminal socket."""
    now = time.monotonic()
    for ticket in [t for t, expires in _tickets.items() if expires < now]:
        del _tickets[ticket]
    ticket = secrets.token_urlsafe(32)
    _tickets[ticket] = now + TICKET_SECONDS
    return ticket


def use_ticket(ticket: str) -> None:
    if _tickets.pop(ticket, 0) < time.monotonic():
        raise TerminalForbidden
