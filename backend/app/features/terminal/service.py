import asyncio
import codecs
import os
import re
import shutil
import sys
import threading
from collections.abc import Iterator, Sequence
from contextlib import suppress
from pathlib import Path
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import SessionFactory
from app.features.events import service as events_service
from app.features.events.schemas import HookEvent, SessionRead
from app.features.terminal.exceptions import (
    CommandNotFound,
    FolderNotAllowed,
    FolderNotFound,
    PromptNotSupported,
    SessionOpenElsewhere,
    TerminalNotFound,
)
from app.features.terminal.schemas import (
    Exit,
    Output,
    ServerMessage,
    SessionChanged,
    TerminalRead,
    TerminalStart,
    TerminalStatus,
)
from app.shared import live

# Same interface on both systems
if sys.platform == "win32":
    from winpty import PtyProcess, WinptyError

    # Writing to a process that has just ended; the reader reports the end
    PROCESS_ENDED: tuple[type[Exception], ...] = (EOFError, OSError, WinptyError)
else:
    from ptyprocess import PtyProcessUnicode as PtyProcess

    PROCESS_ENDED = (EOFError, OSError)

# Tells the hooks which terminal they run in. See install_hooks.py
TERMINAL_VARIABLE = "CLAUDE_DASHBOARD_TERMINAL"
# Size until a page joins
COLS, ROWS = 120, 30
# Replayed when a page joins a running terminal
SCROLLBACK_CHARS = 200_000
# pywinpty's marker for "nothing read", which can end up glued to real output
_WINPTY_FILLER = "0011Ignore"


# What programs ask the terminal (type, cursor position, modes, colours). A page answers as if
# typed, so a question replayed to a second page would put its answer in the prompt
_QUERIES = re.compile(
    r"\x1b\[[>=]?\d*c"
    r"|\x1b\[\??[56]n"
    r"|\x1b\[\??\d+\$p"
    r"|\x1b\[>\d*q"
    r"|\x1b\[\?u"
    r"|\x1b\][\d;]+;\?(?:\x07|\x1b\\)"
    r"|\x1bP[+$]q[^\x1b]*\x1b\\"
)


_UNSAFE_IN_CMD = re.compile(r"[^\w:./ -]")


class Terminal:
    """A `claude` process. It outlives the pages showing it: they join and leave."""

    def __init__(self, process: PtyProcess, session_id: str, cwd: Path) -> None:
        # Changes when Claude Code switches session, e.g. on /clear
        self.session_id = session_id
        self.cwd = cwd
        self.is_running = True
        # Its session sent SessionEnd, so the next one it starts replaces it
        self.session_ended = False
        self._process = process
        self._loop = asyncio.get_running_loop()
        self._scrollback = ""
        self._pages: set[asyncio.Queue[ServerMessage]] = set()
        self._ended = asyncio.Event()
        self._watcher = asyncio.create_task(self._watch())
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        try:
            while True:
                data = self._process.read(65536)
                if sys.platform == "win32":
                    data = data.replace(_WINPTY_FILLER, "")
                self._loop.call_soon_threadsafe(self._output, data)
        except PROCESS_ENDED:
            pass
        finally:
            # RuntimeError: the API is shutting down and its event loop is closed
            with suppress(RuntimeError):
                self._loop.call_soon_threadsafe(self._ended.set)

    def _output(self, data: str) -> None:
        kept = _QUERIES.sub("", data) if self._pages else data
        self._scrollback = (self._scrollback + kept)[-SCROLLBACK_CHARS:]
        self._send(Output(data=data))

    async def _watch(self) -> None:
        await self._ended.wait()
        self.is_running = False
        self._send(Exit())
        # A killed process sends no SessionEnd, and its session would look open for a while
        async with SessionFactory() as session:
            await events_service.end_session(session, self.session_id)
        live.publish()

    def _send(self, message: ServerMessage) -> None:
        for page in self._pages:
            page.put_nowait(message)

    def follow(self, session_id: str) -> None:
        self.session_id = session_id
        self.session_ended = False
        self._send(SessionChanged(session_id=session_id))
        live.publish()

    def join(self) -> asyncio.Queue[ServerMessage]:
        page: asyncio.Queue[ServerMessage] = asyncio.Queue()
        page.put_nowait(Output(data=self._scrollback))
        self._scrollback = _QUERIES.sub("", self._scrollback)
        if not self.is_running:
            page.put_nowait(Exit())
        self._pages.add(page)
        return page

    def leave(self, page: asyncio.Queue[ServerMessage]) -> None:
        self._pages.discard(page)

    async def write(self, data: str) -> None:
        if self.is_running:
            # Blocks while the process is not reading, e.g. on a long paste
            with suppress(*PROCESS_ENDED):
                await asyncio.to_thread(self._process.write, data)

    def resize(self, cols: int, rows: int) -> None:
        if self.is_running:
            with suppress(*PROCESS_ENDED):
                self._process.setwinsize(rows, cols)

    async def close(self) -> None:
        if self.is_running:
            await asyncio.to_thread(self._process.terminate, force=True)
            await asyncio.wait([self._watcher], timeout=2)


# By terminal id, the value of TERMINAL_VARIABLE. Ended ones stay until their session resumes,
# so a page can still show why they ended
_terminals: dict[str, Terminal] = {}
_starting = asyncio.Lock()


def _of_session(session_id: str) -> Iterator[Terminal]:
    return (terminal for terminal in _terminals.values() if terminal.session_id == session_id)


def _running(session_id: str) -> Terminal | None:
    return next((terminal for terminal in _of_session(session_id) if terminal.is_running), None)


def running_sessions() -> set[str]:
    return {terminal.session_id for terminal in _terminals.values() if terminal.is_running}


def get_terminal(session_id: str) -> Terminal:
    terminal = _running(session_id) or next(_of_session(session_id), None)
    if terminal is None:
        raise TerminalNotFound
    return terminal


def moved_terminal(terminal_id: str, hook: HookEvent) -> Terminal | None:
    """The terminal, if this event says its `claude` moved to another session.

    A `claude` that Claude itself runs there sends the same terminal id. It cannot /clear, and
    whatever it starts or resumes, the terminal's own session has not ended.
    """
    terminal = _terminals.get(terminal_id)
    if terminal is None:
        return None
    if hook.session_id == terminal.session_id:
        terminal.session_ended = hook.hook_event_name == "SessionEnd"
        return None
    is_move = hook.source == "clear" or (
        hook.source in ("resume", "fork") and terminal.session_ended
    )
    return terminal if hook.hook_event_name == "SessionStart" and is_move else None


def describe(session: SessionRead) -> TerminalRead:
    """Whether a session has a terminal here, or could have one."""
    status: TerminalStatus = "ended"
    if _running(session.id):
        status = "running"
    elif Path(session.cwd) not in settings.terminal_dirs:
        status = "not_allowed"
    elif session.is_active:
        status = "elsewhere"
    return TerminalRead(session_id=session.id, cwd=session.cwd, status=status)


def _task_arguments(task: TerminalStart) -> list[str]:
    arguments = ["--agent", task.agent] if task.agent else []
    if prompt := task.prompt.strip():
        # The space keeps "-x" from being an option and "update" from being a subcommand
        arguments.append(prompt if prompt.startswith("/") else f" {prompt}")
    return arguments


async def start_session(session: AsyncSession, task: TerminalStart) -> TerminalRead:
    cwd = task.cwd
    if Path(cwd) not in settings.terminal_dirs:
        raise FolderNotAllowed
    session_id = str(uuid4())
    # Recorded first: a process without its row could be neither seen nor closed
    await events_service.create_session(session, session_id, cwd)
    try:
        await _start(Path(cwd), session_id, _task_arguments(task))
    except Exception:
        await events_service.delete_session(session, session_id)
        raise
    return TerminalRead(session_id=session_id, cwd=cwd, status="running")


async def resume_session(session: SessionRead, *, force: bool) -> TerminalRead:
    """Continues a session. `force` is needed when it seems open in another window: two processes
    writing the same session can lose messages."""
    async with _starting:
        terminal = describe(session)
        if terminal.status == "running":
            return terminal
        if terminal.status == "elsewhere" and not force:
            raise SessionOpenElsewhere
        if terminal.status == "not_allowed":
            raise FolderNotAllowed
        await _start(Path(terminal.cwd), session.id)
        return terminal.model_copy(update={"status": "running"})


async def _start(cwd: Path, session_id: str, task: Sequence[str] = ()) -> None:
    # Claude Code cannot resume a session where nothing was written yet
    has_transcript = any(settings.claude_config_dir.glob(f"projects/*/{session_id}.jsonl"))
    option = "--resume" if has_transcript else "--session-id"
    terminal_id = uuid4().hex
    process = await asyncio.to_thread(_spawn, cwd, [option, session_id, *task], terminal_id)
    for key in [key for key, old in _terminals.items() if old.session_id == session_id]:
        del _terminals[key]
    _terminals[terminal_id] = Terminal(process, session_id, cwd)
    live.publish()


def _spawn(cwd: Path, arguments: list[str], terminal_id: str) -> PtyProcess:
    if not cwd.is_dir():
        raise FolderNotFound
    command = shutil.which(settings.claude_command)
    if command is None:
        raise CommandNotFound
    # Windows runs these through cmd.exe, which would run what follows a & in the prompt
    if command.lower().endswith((".cmd", ".bat")) and any(map(_UNSAFE_IN_CMD.search, arguments)):
        raise PromptNotSupported
    env = os.environ | {
        "TERM": "xterm-256color",
        "COLORTERM": "truecolor",
        TERMINAL_VARIABLE: terminal_id,
    }
    process = PtyProcess.spawn(
        [command, *arguments], cwd=str(cwd), env=env, dimensions=(ROWS, COLS)
    )
    if sys.platform != "win32":
        # The default fails on output that is not UTF-8
        process.decoder = codecs.getincrementaldecoder("utf-8")("replace")
    return process


async def close_all() -> None:
    await asyncio.gather(*(terminal.close() for terminal in _terminals.values()))
    _terminals.clear()
