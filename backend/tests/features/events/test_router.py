import json
import time
from pathlib import Path
from typing import Any

import pytest
from anyio.from_thread import start_blocking_portal
from fastapi.testclient import TestClient
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.websockets import WebSocketDisconnect

from app.core.config import settings
from app.features.events import service
from app.features.terminal import service as terminal_service
from app.main import app
from app.shared import live
from tests.features.events.conftest import SendHook
from tests.helpers import MaxQueries


async def _events(client: AsyncClient, **params: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = (await client.get("/api/events", params=params)).json()
    return events


async def _session(client: AsyncClient) -> dict[str, Any]:
    [session] = (await client.get("/api/events/sessions")).json()
    assert isinstance(session, dict)
    return session


async def test_rejects_missing_or_wrong_token(client: AsyncClient, send_hook: SendHook) -> None:
    body = {"session_id": "s1", "cwd": "/w", "hook_event_name": "Stop"}
    assert (await client.post("/api/events", json=body)).status_code == 401
    wrong = {"Authorization": "Bearer nope"}
    assert (await client.post("/api/events", json=body, headers=wrong)).status_code == 401
    assert (await client.get("/api/events/sessions")).json() == []


async def test_rejects_unknown_host(client: AsyncClient) -> None:
    res = await client.get("/api/events/sessions", headers={"Host": "evil.example"})
    assert res.status_code == 400


async def test_session_follows_its_events(client: AsyncClient, send_hook: SendHook) -> None:
    assert (await send_hook("SessionStart", source="startup", model="opus")).status_code == 204
    session = await _session(client)
    assert (session["cwd"], session["model"]) == ("/work/app", "opus")
    assert (session["is_active"], session["is_working"]) == (True, False)

    await send_hook("UserPromptSubmit", prompt="olá")
    assert (await _session(client))["is_working"] is True
    await send_hook("Stop")
    # A background subagent does not restart the main turn
    await send_hook("PreToolUse", tool_name="Read", agent_id="a1", tool_input={})
    assert (await _session(client))["is_working"] is False
    await send_hook("SessionEnd")
    assert (await _session(client))["is_active"] is False
    await send_hook("SessionStart", source="resume")
    assert (await _session(client))["is_active"] is True


async def test_event_before_session_start_creates_the_session(
    client: AsyncClient, send_hook: SendHook
) -> None:
    await send_hook("PreToolUse", tool_name="Bash", tool_input={"command": "ls"})
    assert (await _session(client))["is_working"] is True
    # Moving to another folder mid-session does not change the project
    await send_hook("PreToolUse", cwd="/work/app/sub", tool_name="Bash", tool_input={})
    assert (await _session(client))["cwd"] == "/work/app"
    await send_hook("SessionStart", cwd="/work/app/sub", source="compact")
    assert (await _session(client))["cwd"] == "/work/app"


async def test_never_stores_file_contents_or_tool_output(
    client: AsyncClient, session: AsyncSession, send_hook: SendHook
) -> None:
    await send_hook(
        "PostToolUse",
        tool_name="Write",
        tool_input={"file_path": "/work/app/a.py", "content": "PRIVATE-CONTENT"},
        tool_response={"output": "PRIVATE-OUTPUT"},
    )
    await send_hook("PreToolUse", tool_name="mcp__db__run", tool_input={"query": "PRIVATE-MCP"})
    stored = str((await session.execute(text("SELECT event::text FROM event"))).all())
    assert "/work/app/a.py" in stored
    assert "PRIVATE" not in stored


async def test_lists_events_with_filters(
    client: AsyncClient, send_hook: SendHook, max_queries: MaxQueries
) -> None:
    await send_hook("UserPromptSubmit", prompt="um")
    await send_hook("UserPromptSubmit", prompt="dois")
    await send_hook("UserPromptSubmit", prompt="três", session_id="s2", cwd="/work/other")
    with max_queries(1):
        assert [e["summary"] for e in await _events(client)] == ["três", "dois", "um"]
    with max_queries(1):
        assert [e["summary"] for e in await _events(client, session_id="s1")] == ["dois", "um"]
    with max_queries(1):
        assert len((await client.get("/api/events/sessions")).json()) == 2
    assert (await client.get("/api/events", params={"limit": 501})).status_code == 422


async def test_stats(
    client: AsyncClient,
    send_hook: SendHook,
    max_queries: MaxQueries,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "claude_config_dir", tmp_path)
    transcript = tmp_path / "projects" / "app" / "s1.jsonl"
    transcript.parent.mkdir(parents=True)
    usage = {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100}
    message = {"type": "assistant", "message": {"id": "m1", "model": "opus", "usage": usage}}
    cost = {"type": "cost-state", "totalCostUSD": 0.25, "hasUnknownModelCost": False}
    transcript.write_text("\n".join(json.dumps(line) for line in (message, message, cost)))

    await send_hook("UserPromptSubmit", prompt="x")
    for number in range(3):
        await send_hook("PreToolUse", tool_name="Bash", tool_use_id=str(number), tool_input={})
    await send_hook("PostToolUseFailure", tool_name="Bash", tool_use_id="0", error="falhou")
    await send_hook("PreToolUse", tool_name="Read", tool_input={})
    await send_hook("SessionEnd", transcript_path=str(transcript))
    await send_hook("UserPromptSubmit", session_id="s2", cwd="/work/other", prompt="y")

    with max_queries(3):
        stats = (await client.get("/api/events/stats")).json()
    assert [p["cwd"] for p in stats["projects"]] == ["/work/app", "/work/other"]
    app_stats = stats["projects"][0]
    assert (app_stats["prompts"], app_stats["tool_calls"], app_stats["tool_errors"]) == (1, 4, 1)
    assert (app_stats["input_tokens"], app_stats["output_tokens"]) == (10, 5)
    assert app_stats["cost_usd"] == 0.25
    assert stats["projects"][1]["cost_usd"] is None
    assert {s["id"]: s["context_tokens"] for s in stats["sessions"]} == {"s1": 110, "s2": None}
    assert stats["tools"] == [
        {"name": "Bash", "calls": 3, "errors": 1},
        {"name": "Read", "calls": 1, "errors": 0},
    ]
    only_other = (await client.get("/api/events/stats", params={"cwd": "/work/other"})).json()
    assert only_other["tools"] == []
    assert len(only_other["sessions"]) == 1


async def test_purge_deletes_only_old_sessions(
    client: AsyncClient, session: AsyncSession, send_hook: SendHook
) -> None:
    await send_hook("UserPromptSubmit", session_id="old", prompt="x")
    await send_hook("UserPromptSubmit", session_id="new", prompt="y")
    await session.execute(
        text("UPDATE session SET last_event_at = now() - interval '31 days' WHERE id = 'old'")
    )
    await service.purge(session)
    assert [e["session_id"] for e in await _events(client)] == ["new"]


def test_socket_tells_the_dashboard_about_changes() -> None:
    headers = {"Host": "localhost", "Origin": "http://localhost:5173"}
    browser = TestClient(app, base_url="http://localhost")
    with start_blocking_portal("asyncio") as portal:
        browser.portal = portal
        with browser.websocket_connect("/api/ws/events", headers=headers) as socket:
            while not live._subscribers:
                time.sleep(0.01)
            portal.call(live.publish)
            assert socket.receive_text() == "changed"
    assert not live._subscribers


async def test_recording_an_event_publishes_it(send_hook: SendHook) -> None:
    queue = live.subscribe()
    try:
        await send_hook("Stop")
        assert queue.full()
    finally:
        live.unsubscribe(queue)


async def test_empty_token_file_lets_nobody_in(client: AsyncClient, send_hook: SendHook) -> None:
    settings.hook_header_file.write_text("")
    body = {"session_id": "s1", "cwd": "/w", "hook_event_name": "Stop"}
    assert (await client.post("/api/events", json=body)).status_code == 401


@pytest.mark.parametrize("origin", [None, "http://evil.example", "http://localhost:9999"])
def test_socket_rejects_other_origins(origin: str | None) -> None:
    # The test client's sockets ignore base_url, so Host is explicit
    headers = {"Host": "localhost"} | ({"Origin": origin} if origin else {})
    browser = TestClient(app, base_url="http://localhost")
    with (
        pytest.raises(WebSocketDisconnect) as refused,
        browser.websocket_connect("/api/ws/events", headers=headers),
    ):
        pass
    assert refused.value.code == 1008


async def test_session_started_here_is_listed_before_its_first_event(
    client: AsyncClient, session: AsyncSession, send_hook: SendHook, monkeypatch: pytest.MonkeyPatch
) -> None:
    await service.create_session(session, "s1", "/work/app")
    listed = await _session(client)
    assert (listed["cwd"], listed["is_active"], listed["has_terminal"]) == (
        "/work/app",
        True,
        False,
    )

    # Idle for hours, but its process still runs
    await session.execute(text("UPDATE session SET last_event_at = now() - interval '5 hours'"))
    session.expire_all()
    assert not (await _session(client))["is_active"]
    monkeypatch.setattr(terminal_service, "running_sessions", lambda: {"s1"})
    listed = await _session(client)
    assert (listed["is_active"], listed["has_terminal"]) == (True, True)

    await send_hook("SessionStart", source="startup", model="opus")
    await service.create_session(session, "s1", "/ignored")
    listed = await _session(client)
    assert (listed["cwd"], listed["model"]) == ("/work/app", "opus")


async def test_detail_of_one_session(
    client: AsyncClient, session: AsyncSession, send_hook: SendHook, max_queries: MaxQueries
) -> None:
    await send_hook("UserPromptSubmit", prompt="olá")
    await send_hook("PreToolUse", tool_name="Bash", tool_input={"command": "ls"})
    await send_hook("PreToolUse", session_id="s2", tool_name="Read")

    with max_queries(3):
        detail = (await client.get("/api/events/sessions/s1")).json()
    assert (detail["session"]["is_working"], detail["session"]["has_terminal"]) == (True, False)
    assert (detail["stats"]["prompts"], detail["stats"]["tool_calls"]) == (1, 1)
    assert detail["tools"] == [{"name": "Bash", "calls": 1, "errors": 0}]
    assert (await client.get("/api/events/sessions/unknown")).status_code == 404

    await service.end_session(session, "s1")
    session.expire_all()
    ended = (await client.get("/api/events/sessions/s1")).json()["session"]
    assert (ended["is_active"], ended["is_working"]) == (False, False)
    assert (await client.get("/api/events/sessions/s2")).json()["session"]["is_active"]


async def _needs_answer(client: AsyncClient) -> bool:
    return bool((await _session(client))["needs_answer"])


async def test_waits_for_permission_until_that_call_ends(
    client: AsyncClient, send_hook: SendHook, max_queries: MaxQueries
) -> None:
    push = {"tool_name": "Bash", "tool_input": {"command": "git push"}}
    await send_hook("UserPromptSubmit", prompt="publica")
    await send_hook("PreToolUse", **push)
    assert not await _needs_answer(client)
    await send_hook("PermissionRequest", **push)
    # Another call of the same batch and the same call by a subagent change nothing
    await send_hook("PostToolUse", tool_name="Bash", tool_input={"command": "ls"})
    await send_hook("PostToolUse", agent_id="a1", **push)
    await send_hook("PreToolUse", tool_name="Read", tool_input={"file_path": "a.py"})
    with max_queries(1):
        session = await _session(client)
    assert session["needs_answer"]
    assert session["activity"]["type"] == "PermissionRequest"
    assert session["activity"]["summary"] == "git push"

    await send_hook("PostToolUse", **push)
    session = await _session(client)
    assert not session["needs_answer"]
    assert session["activity"]["summary"] == "a.py"


async def test_question_waits_for_its_answer(client: AsyncClient, send_hook: SendHook) -> None:
    await send_hook("PreToolUse", tool_name="AskUserQuestion", tool_input={"questions": []})
    assert await _needs_answer(client)
    await send_hook("PostToolUse", tool_name="AskUserQuestion", tool_input={"answers": {}})
    assert not await _needs_answer(client)


async def test_permission_denied_by_the_user(client: AsyncClient, send_hook: SendHook) -> None:
    for answer in ("PostToolBatch", "Interrupt", "UserPromptSubmit", "Stop"):
        await send_hook("PermissionRequest", tool_name="Bash", tool_input={"command": "ls"})
        assert await _needs_answer(client)
        await send_hook(answer, prompt="não")
        assert not await _needs_answer(client), answer
    assert "PostToolBatch" not in {event["type"] for event in await _events(client)}


async def test_background_agent_still_waits_after_the_turn(
    client: AsyncClient, send_hook: SendHook
) -> None:
    await send_hook("SessionStart", model="opus")
    await send_hook(
        "PermissionRequest", agent_id="a1", model="haiku", tool_name="Bash", tool_input={}
    )
    await send_hook("PostToolBatch")
    await send_hook("Stop")
    session = await _session(client)
    assert (session["needs_answer"], session["model"]) == (True, "opus")
    await send_hook("SubagentStop", agent_id="a1")
    assert not await _needs_answer(client)


async def test_ended_session_waits_for_nothing(client: AsyncClient, send_hook: SendHook) -> None:
    await send_hook("UserPromptSubmit", prompt="olá")
    assert (await _session(client))["activity"]["summary"] == "olá"
    await send_hook("PermissionRequest", tool_name="Bash", tool_input={})
    await send_hook("SessionEnd")
    session = await _session(client)
    assert (session["needs_answer"], session["activity"]) == (False, None)


async def test_title_is_the_first_prompt_unless_the_user_names_it(
    client: AsyncClient, send_hook: SendHook
) -> None:
    await send_hook("SessionStart", source="startup")
    assert (await _session(client))["title"] is None
    await send_hook("UserPromptSubmit", prompt="\n  Corrige o login\ncom detalhes")
    await send_hook("UserPromptSubmit", prompt="continua")
    assert (await _session(client))["title"] == "Corrige o login"
    await send_hook("UserPromptSubmit", prompt="mais", session_title="Login " + "x" * 100)
    await send_hook("UserPromptSubmit", prompt="e agora")
    title = (await _session(client))["title"]
    assert title.startswith("Login x")
    assert len(title) == 81
