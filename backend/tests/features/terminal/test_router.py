import re
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from anyio.from_thread import start_blocking_portal
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession
from starlette.websockets import WebSocketDisconnect

from app.core.config import settings
from app.core.database import get_session
from app.features.events import service as events_service
from app.features.events.dependencies import hook_header
from app.features.events.models import Session
from app.features.events.schemas import HookEvent
from app.features.terminal import service
from app.features.terminal.exceptions import PromptNotSupported
from app.features.terminal.schemas import Output
from app.main import app

# The test client's sockets ignore base_url, so Host is explicit
HOST = {"Host": "localhost"}
ORIGIN = HOST | {"Origin": "http://localhost:5173"}
SESSION = "11111111-2222-4333-8444-555555555555"


# Stands in for claude: shows its arguments and the variable hooks send back, then runs Python
FAKE_CLAUDE = """
import code, os, sys
print("args", *sys.argv[1:])
print("terminal", os.environ["CLAUDE_DASHBOARD_TERMINAL"], "ready")
code.interact(banner="")
"""


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    """An allowed folder, with a fake claude installed as a script, as npm does."""
    script = tmp_path / "claude.py"
    script.write_text(FAKE_CLAUDE)
    command = tmp_path / ("claude.cmd" if sys.platform == "win32" else "claude")
    if sys.platform == "win32":
        command.write_text(f'@"{sys.executable}" "{script}" %*\n')
    else:
        command.write_text(f'#!/bin/sh\n"{sys.executable}" "{script}" "$@"\n')
        command.chmod(0o755)
    monkeypatch.setattr(settings, "terminal_dirs", [tmp_path])
    monkeypatch.setattr(settings, "claude_command", str(command))
    monkeypatch.setattr(settings, "claude_config_dir", tmp_path / "config")
    return str(tmp_path)


def _write_transcript(session_id: str) -> None:
    file = settings.claude_config_dir / "projects" / "app" / f"{session_id}.jsonl"
    file.parent.mkdir(parents=True)
    file.touch()


@pytest.fixture
def sessions(monkeypatch: pytest.MonkeyPatch) -> dict[str, Session]:
    """The recorded sessions, in place of the database: these tests run in another event loop."""
    rows: dict[str, Session] = {}

    async def get_session(_session: object, session_id: str) -> Session | None:
        return rows.get(session_id)

    async def create_session(_session: object, session_id: str, cwd: str) -> None:
        now = datetime.now(UTC)
        rows[session_id] = Session(
            id=session_id, cwd=cwd, started_at=now, last_event_at=now, is_working=False
        )

    async def delete_session(_session: object, session_id: str) -> None:
        del rows[session_id]

    async def end_session(_session: object, session_id: str) -> None:
        if session_id in rows:
            rows[session_id].ended_at = datetime.now(UTC)

    async def record(session: object, hook: HookEvent) -> None:
        await create_session(session, hook.session_id, hook.cwd)

    monkeypatch.setattr(events_service, "get_session", get_session)
    monkeypatch.setattr(events_service, "create_session", create_session)
    monkeypatch.setattr(events_service, "delete_session", delete_session)
    monkeypatch.setattr(events_service, "end_session", end_session)
    monkeypatch.setattr(events_service, "record", record)
    return rows


@pytest.fixture
def browser(sessions: dict[str, Session]) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: None
    app_client = TestClient(app, base_url="http://localhost", client=("127.0.0.1", 1234))
    with start_blocking_portal("asyncio") as portal:
        # One event loop for every request, as in the real server
        app_client.portal = portal
        yield app_client
        portal.call(service.close_all)
    app.dependency_overrides.clear()


def _new_session(browser: TestClient, folder: str) -> str:
    response = browser.post("/api/terminal/sessions", json={"cwd": folder}, headers=ORIGIN)
    assert response.status_code == 201, response.text
    session_id: str = response.json()["session_id"]
    return session_id


def _status(browser: TestClient, session_id: str) -> str:
    status: str = browser.get(f"/api/terminal/sessions/{session_id}").json()["status"]
    return status


def _resume(browser: TestClient, session_id: str, *, force: bool = False) -> Any:
    url = f"/api/terminal/sessions/{session_id}/resume"
    return browser.post(url, json={"force": force}, headers=ORIGIN)


@contextmanager
def _join(browser: TestClient, session_id: str, **fields: Any) -> Iterator[WebSocketTestSession]:
    ticket = browser.post("/api/terminal/tickets", headers=ORIGIN).json()["ticket"]
    start = {"type": "start", "ticket": ticket, "session_id": session_id, "cols": 80, "rows": 24}
    with browser.websocket_connect("/api/ws/terminal", headers=ORIGIN) as socket:
        socket.send_json(start | fields)
        yield socket


def _close(socket: WebSocketTestSession) -> None:
    socket.send_json({"type": "close"})
    while socket.receive_json()["type"] != "exit":
        pass


def _recorded(folder: str, *, ended: bool) -> Session:
    now = datetime.now(UTC)
    return Session(
        id=SESSION,
        cwd=folder,
        started_at=now,
        last_event_at=now,
        ended_at=now if ended else None,
        is_working=False,
    )


def _read_until(socket: WebSocketTestSession, expected: str) -> str:
    output = ""
    while expected not in output:
        message = socket.receive_json()
        assert message["type"] == "output", (message, output)
        output += message["data"]
    return output


def test_runs_survives_disconnect_and_closes(browser: TestClient, folder: str) -> None:
    session_id = _new_session(browser, folder)
    with _join(browser, session_id) as socket:
        _read_until(socket, f"args --session-id {session_id}")
        socket.send_json({"type": "resize", "cols": 100, "rows": 30})
        socket.send_json({"type": "input", "data": "x = 6 * 7\r"})
        socket.send_json({"type": "input", "data": "print('r', x)\r"})
        _read_until(socket, "r 42")
    assert _status(browser, session_id) == "running"

    # Same process: x still exists, and what was on screen comes back
    with _join(browser, session_id) as socket:
        _read_until(socket, "r 42")
        socket.send_json({"type": "input", "data": "print('again', x + 1)\r"})
        _read_until(socket, "again 43")
        _close(socket)
    assert _status(browser, session_id) == "ended"


def test_questions_to_the_terminal_are_not_replayed(browser: TestClient, folder: str) -> None:
    session_id = _new_session(browser, folder)
    [terminal] = service._terminals.values()

    async def ask(question: str) -> None:
        terminal._output(f"{question}asked")

    async def screen() -> str:
        page = terminal.join()
        message = page.get_nowait()
        terminal.leave(page)
        assert isinstance(message, Output)
        return message.data

    portal = browser.portal
    assert portal
    # Nobody has answered it yet: the first page does, the second must not
    portal.call(ask, "\x1b[c")
    assert "\x1b[c" in portal.call(screen)
    assert "\x1b[c" not in portal.call(screen)
    with _join(browser, session_id) as socket:
        _read_until(socket, "asked")
        portal.call(ask, "\x1b[6n\x1b]11;?\x07\x1b[31m")
        _read_until(socket, "asked")
    replayed = portal.call(screen)
    assert "\x1b[6n" not in replayed and "]11;?" not in replayed
    assert "\x1b[31m" in replayed


def test_two_sessions_in_one_folder(browser: TestClient, folder: str) -> None:
    first, second = _new_session(browser, folder), _new_session(browser, folder)
    with _join(browser, first) as socket:
        _read_until(socket, first)
        _close(socket)
    assert (_status(browser, first), _status(browser, second)) == ("ended", "running")


def test_resumes_an_ended_session(
    browser: TestClient, folder: str, sessions: dict[str, Session]
) -> None:
    sessions[SESSION] = _recorded(folder, ended=True)
    _write_transcript(SESSION)
    assert _status(browser, SESSION) == "ended"
    assert _resume(browser, SESSION).json()["status"] == "running"
    with _join(browser, SESSION) as socket:
        _read_until(socket, f"args --resume {SESSION}")
        # Already running: the same terminal, not a second process
        assert _resume(browser, SESSION).status_code == 200
        assert len(service._terminals) == 1
        # Killed, so no SessionEnd arrives: it must not look open elsewhere
        sessions[SESSION].ended_at = None
        _close(socket)
    while _status(browser, SESSION) != "ended":
        time.sleep(0.01)


def test_resumes_a_session_where_nothing_was_written(browser: TestClient, folder: str) -> None:
    session_id = _new_session(browser, folder)
    with _join(browser, session_id) as socket:
        _close(socket)
    while _status(browser, session_id) != "ended":
        time.sleep(0.01)
    assert _resume(browser, session_id).json()["status"] == "running"
    with _join(browser, session_id) as socket:
        # Claude Code answers --resume with "No conversation found"
        _read_until(socket, f"args --session-id {session_id}")


def test_session_open_elsewhere_needs_force(
    browser: TestClient, folder: str, sessions: dict[str, Session]
) -> None:
    sessions[SESSION] = _recorded(folder, ended=False)
    assert _status(browser, SESSION) == "elsewhere"
    assert _resume(browser, SESSION).status_code == 409
    assert _resume(browser, SESSION, force=True).json()["status"] == "running"


def test_follows_the_process_to_another_session(
    browser: TestClient,
    folder: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    sessions: dict[str, Session],
) -> None:
    monkeypatch.setattr(settings, "hook_header_file", tmp_path / "hook-header")
    name, _, token = hook_header().partition(": ")
    first, other = _new_session(browser, folder), str(uuid4())

    def send(event: str, session_id: str, source: str | None = None) -> None:
        body = {"hook_event_name": event, "source": source, "cwd": str(tmp_path / "sub")}
        headers = {name: token, "X-Dashboard-Terminal": terminal_id}
        body |= {"session_id": session_id}
        assert browser.post("/api/events", json=body, headers=headers).status_code == 204

    def next_session(socket: WebSocketTestSession) -> str:
        while (message := socket.receive_json())["type"] == "output":
            pass
        assert message["type"] == "session"
        followed: str = message["session_id"]
        return followed

    with _join(browser, first) as socket:
        found = re.search(r"terminal (\w+) ready", _read_until(socket, "ready"))
        assert found
        terminal_id = found[1]
        # A claude that Claude itself runs in this terminal: the session goes on
        send("SessionStart", str(uuid4()), "startup")
        nested = str(uuid4())
        send("SessionStart", nested, "resume")
        send("SessionEnd", nested)
        assert _status(browser, first) == "running"

        send("SessionStart", SESSION, "clear")
        assert next_session(socket) == SESSION
        assert _status(browser, SESSION) == "running"
        # Claude was in a subfolder; the session belongs to the terminal's
        assert sessions[SESSION].cwd == folder

        send("SessionEnd", SESSION)
        send("SessionStart", other, "resume")
        assert next_session(socket) == other
    assert _status(browser, other) == "running"


def test_refuses_folders_outside_the_list(
    browser: TestClient, folder: str, sessions: dict[str, Session]
) -> None:
    subfolder = str(Path(folder) / "sub")
    Path(subfolder).mkdir()
    response = browser.post("/api/terminal/sessions", json={"cwd": subfolder}, headers=ORIGIN)
    assert response.status_code == 403
    sessions[SESSION] = _recorded(subfolder, ended=True)
    assert _status(browser, SESSION) == "not_allowed"
    assert _resume(browser, SESSION, force=True).status_code == 403
    assert not service._terminals


def test_refuses_unknown_sessions(browser: TestClient, folder: str) -> None:
    assert _resume(browser, SESSION).status_code == 404
    # Would reach the command line
    assert _resume(browser, "--dangerously-skip-permissions").status_code == 422
    with _join(browser, SESSION) as socket:
        assert socket.receive_json()["type"] == "error"


def test_missing_command(
    browser: TestClient,
    folder: str,
    monkeypatch: pytest.MonkeyPatch,
    sessions: dict[str, Session],
) -> None:
    monkeypatch.setattr(settings, "claude_command", "no-such-command")
    response = browser.post("/api/terminal/sessions", json={"cwd": folder}, headers=ORIGIN)
    assert "CLAUDE_COMMAND" in response.json()["message"]
    # Not left in the list as a session that never ran
    assert not sessions


@pytest.mark.parametrize("fields", [{"ticket": "wrong"}, {"cols": 0}])
def test_refuses_bad_join(browser: TestClient, folder: str, fields: dict[str, Any]) -> None:
    with _join(browser, _new_session(browser, folder), **fields) as socket:
        assert socket.receive_json()["type"] == "error"


def test_ticket_works_once(browser: TestClient, folder: str) -> None:
    session_id = _new_session(browser, folder)
    ticket = browser.post("/api/terminal/tickets", headers=ORIGIN).json()["ticket"]
    for expected in ("output", "error"):
        with _join(browser, session_id, ticket=ticket) as socket:
            assert socket.receive_json()["type"] == expected


@pytest.mark.parametrize("headers", [HOST, HOST | {"Origin": "http://evil.example"}])
def test_refuses_other_origins(browser: TestClient, headers: dict[str, str]) -> None:
    assert browser.post("/api/terminal/tickets", headers=headers).status_code == 403
    for url in ("/api/terminal/sessions", f"/api/terminal/sessions/{SESSION}/resume"):
        assert browser.post(url, json={"cwd": "/"}, headers=headers).status_code == 403
    with (
        pytest.raises(WebSocketDisconnect) as refused,
        browser.websocket_connect("/api/ws/terminal", headers=headers),
    ):
        pass
    assert refused.value.code == 1008


def test_refuses_other_machines() -> None:
    remote = TestClient(app, base_url="http://localhost", client=("192.168.1.20", 1234))
    assert remote.post("/api/terminal/tickets", headers=ORIGIN).status_code == 403


def test_starts_with_a_task(
    browser: TestClient, folder: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    started: list[list[str]] = []
    spawn = service._spawn

    def record(cwd: Path, arguments: list[str], terminal_id: str) -> Any:
        started.append(arguments[2:])
        return spawn(cwd, arguments[:2], terminal_id)

    monkeypatch.setattr(service, "_spawn", record)
    for task in (
        {"prompt": " "},
        {"prompt": "--help"},
        {"prompt": "/review já", "agent": "kit:db:schema"},
    ):
        body = {"cwd": folder} | task
        response = browser.post("/api/terminal/sessions", json=body, headers=ORIGIN)
        assert response.status_code == 201, response.text
    # Never an option or a subcommand of claude
    assert started == [[], [" --help"], ["--agent", "kit:db:schema", "/review já"]]

    for bad in ({"agent": "--dangerously-skip-permissions"}, {"prompt": "a\0b"}):
        response = browser.post(
            "/api/terminal/sessions", json={"cwd": folder} | bad, headers=ORIGIN
        )
        assert response.status_code == 422


def test_prompt_reaches_the_command_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prompt = ' diz "olá" & echo %PATH% ^ \\" $HOME `x`\nfim\\'
    output = tmp_path / "output"
    show = "import sys, pathlib; pathlib.Path(sys.argv[1]).write_text(sys.argv[2], 'utf-8')"
    monkeypatch.setattr(settings, "claude_command", sys.executable)
    process = service._spawn(tmp_path, ["-c", show, str(output), prompt], "t1")
    deadline = time.monotonic() + 10
    while process.isalive() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert output.read_text("utf-8") == prompt


@pytest.mark.skipif(sys.platform != "win32", reason="cmd.exe only exists on Windows")
def test_refuses_prompts_cmd_would_run(folder: str) -> None:
    with pytest.raises(PromptNotSupported):
        service._spawn(Path(folder), ["--session-id", SESSION, " olá & calc"], "t1")
