import asyncio
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.features.events import service as events_service
from app.features.events.exceptions import SessionNotFound
from app.features.inventory.exceptions import ProjectNotFound
from app.features.inventory.memory import read_memory
from app.features.inventory.scan import scan
from app.features.inventory.schemas import Inventory, InventoryItem, MemoryFile


async def _check_project(session: AsyncSession, cwd: str) -> None:
    """Only folders Claude ran in, or may run in from here, are read."""
    if Path(cwd) in settings.terminal_dirs:
        return
    if not await events_service.is_known_project(session, cwd):
        raise ProjectNotFound


async def get_memory(session: AsyncSession, cwd: str | None) -> list[MemoryFile]:
    if cwd is not None:
        await _check_project(session, cwd)
    return await asyncio.to_thread(
        read_memory, settings.claude_config_dir, Path(cwd) if cwd is not None else None
    )


async def get_inventory(
    session: AsyncSession, *, cwd: str | None, session_id: str | None
) -> Inventory:
    """What is on disk, with how often each item was used."""
    if session_id is not None:
        row = await events_service.get_session(session, session_id)
        if row is None:
            raise SessionNotFound
        cwd = row.cwd
    elif cwd is not None:
        await _check_project(session, cwd)
    inventory = await asyncio.to_thread(
        scan, settings.claude_config_dir, Path(cwd) if cwd is not None else None
    )
    used_items = await events_service.item_usage(session, cwd=cwd, session_id=session_id)
    # A skill and an agent can share a name
    usage = {(item.name, item.kind == "agent"): item for item in used_items}
    for item in inventory.items:
        if used := usage.get((item.name, item.kind == "agent")):
            item.uses = used.uses
            item.last_used_at = used.last_used_at
            item.in_use = used.in_use
    for plugin in inventory.plugins:
        plugin.uses = sum(item.uses for item in inventory.items if item.source == plugin.name)
    on_disk = {(item.name, item.kind == "agent") for item in inventory.items}
    # Built into Claude Code, or since removed
    inventory.items += [
        InventoryItem(
            name=used.name,
            kind=used.kind,
            source="other",
            description=None,
            uses=used.uses,
            last_used_at=used.last_used_at,
            in_use=used.in_use,
        )
        for key, used in usage.items()
        if key not in on_disk
    ]
    return inventory
