import os
import secrets
import tempfile
from typing import Annotated

from fastapi import Header

from app.core.config import settings
from app.features.events.exceptions import InvalidHookToken


def hook_header() -> str:
    """`Authorization: Bearer ...`, in a file curl reads, so the token is not in settings.json."""
    file = settings.hook_header_file
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        # Moved into place once complete, so nobody reads a half-written token
        descriptor, temporary = tempfile.mkstemp(dir=file.parent)
        with os.fdopen(descriptor, "w", encoding="ascii", newline="\n") as out:
            out.write(f"Authorization: Bearer {secrets.token_urlsafe(32)}\n")
        os.replace(temporary, file)
    return file.read_text(encoding="ascii").strip()


def valid_hook_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = hook_header().partition(": ")[2]
    if not expected or not secrets.compare_digest(authorization.encode(), expected.encode()):
        raise InvalidHookToken
