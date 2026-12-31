from datetime import datetime
from typing import Literal

from app.shared.schemas import APISchema

ItemKind = Literal["skill", "command", "agent"]
# "claude": notes Claude keeps about the project
MemorySource = Literal["project", "claude", "user"]


class PluginRead(APISchema):
    name: str
    version: str | None
    is_enabled: bool
    # Of its skills, commands and agents
    uses: int = 0


class InventoryItem(APISchema):
    # As Claude Code writes it: plugin items are "plugin:name"
    name: str
    kind: ItemKind
    # Where it comes from: "project", "user", a plugin name, or "other" (seen in use, not on disk)
    source: str
    description: str | None
    uses: int = 0
    last_used_at: datetime | None = None
    in_use: bool = False


class Inventory(APISchema):
    plugins: list[PluginRead]
    items: list[InventoryItem]


class MemoryFile(APISchema):
    source: MemorySource
    # Inside the source's folder
    path: str
    text: str
    is_cut: bool
