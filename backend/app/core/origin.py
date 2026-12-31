"""Browser requests that can act on this machine must come from the dashboard's own pages."""

from starlette.requests import HTTPConnection

from app.core.config import settings


def is_allowed_origin(connection: HTTPConnection) -> bool:
    """WebSockets ignore the same-origin policy, so the server has to check Origin itself."""
    return connection.headers.get("origin") in settings.allowed_origins


def is_loopback(connection: HTTPConnection) -> bool:
    return connection.client is not None and connection.client.host in ("127.0.0.1", "::1")
