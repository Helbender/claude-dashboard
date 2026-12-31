import asyncio
from pathlib import Path

from fastapi import APIRouter

from app.core.database import SessionDep
from app.features.changes.schemas import Changes
from app.features.changes.service import read_changes
from app.features.events import service as events_service
from app.features.events.exceptions import SessionNotFound

router = APIRouter(prefix="/changes", tags=["changes"])


@router.get("/{session_id}")
async def get_changes(session: SessionDep, session_id: str) -> Changes:
    """Uncommitted changes in the session's folder, whoever made them."""
    row = await events_service.get_session(session, session_id)
    if row is None:
        raise SessionNotFound
    return await asyncio.to_thread(read_changes, Path(row.cwd))
