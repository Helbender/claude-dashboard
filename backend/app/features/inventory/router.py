from fastapi import APIRouter

from app.core.database import SessionDep
from app.features.inventory import service
from app.features.inventory.schemas import Inventory, MemoryFile

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("")
async def get_inventory(
    session: SessionDep, cwd: str | None = None, session_id: str | None = None
) -> Inventory:
    """Of a project, or of one session: its project's items, with only its own uses."""
    return await service.get_inventory(session, cwd=cwd, session_id=session_id)


@router.get("/memory")
async def get_memory(session: SessionDep, cwd: str | None = None) -> list[MemoryFile]:
    """The user's memory and, with `cwd`, the project's."""
    return await service.get_memory(session, cwd)
