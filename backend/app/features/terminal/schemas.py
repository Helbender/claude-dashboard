from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from app.shared.schemas import APISchema

Size = Annotated[int, Field(ge=1, le=1000)]


# "elsewhere": open in a window the dashboard did not start
TerminalStatus = Literal["running", "ended", "elsewhere", "not_allowed"]


class TerminalRead(APISchema):
    session_id: str
    cwd: str
    status: TerminalStatus


class TerminalStart(APISchema):
    cwd: str
    # First message; a skill or command is part of it: "/name what to do"
    prompt: Annotated[str, Field(max_length=8000, pattern=r"^[^\x00]*$")] = ""
    agent: Annotated[str, Field(max_length=200, pattern=r"^\w[\w:. -]*$")] | None = None


class TerminalResume(APISchema):
    force: bool = False


class Ticket(APISchema):
    ticket: str


class Start(APISchema):
    """First message of the socket: joins the terminal of a session."""

    type: Literal["start"]
    ticket: str
    session_id: str
    cols: Size
    rows: Size


class Input(APISchema):
    type: Literal["input"]
    data: str


class Resize(APISchema):
    type: Literal["resize"]
    cols: Size
    rows: Size


class Close(APISchema):
    """Ends the process. Closing the socket alone leaves it running."""

    type: Literal["close"]


ClientMessage = Annotated[Input | Resize | Close, Field(discriminator="type")]
client_message: TypeAdapter[ClientMessage] = TypeAdapter(ClientMessage)


class Output(APISchema):
    type: Literal["output"] = "output"
    data: str


class SessionChanged(APISchema):
    """The process moved to another session, e.g. on /clear."""

    type: Literal["session"] = "session"
    session_id: str


class Exit(APISchema):
    type: Literal["exit"] = "exit"


class Error(APISchema):
    type: Literal["error"] = "error"
    message: str


ServerMessage = Output | SessionChanged | Exit | Error
