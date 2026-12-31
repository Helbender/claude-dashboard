from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient, Response

from app.core.config import settings
from app.features.events.dependencies import hook_header

SendHook = Callable[..., Awaitable[Response]]


@pytest.fixture
def send_hook(client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SendHook:
    """Send a hook event as curl does, with a token of its own."""
    monkeypatch.setattr(settings, "hook_header_file", tmp_path / "hook-header")
    name, _, value = hook_header().partition(": ")

    async def send(event: str, **fields: Any) -> Response:
        body = {"session_id": "s1", "cwd": "/work/app", "hook_event_name": event, **fields}
        return await client.post("/api/events", json=body, headers={name: value})

    return send
