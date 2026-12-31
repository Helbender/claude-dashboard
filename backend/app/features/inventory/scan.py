"""Reads skills, commands, agents and plugins from disk, the way Claude Code finds them."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

from app.features.inventory.schemas import Inventory, InventoryItem, PluginRead

MAX_DESCRIPTION = 400


def _frontmatter(file: Path) -> dict[str, Any]:
    """The YAML at the top of the file; empty if there is none or it is broken."""
    try:
        text = file.read_text(encoding="utf-8")
        if not text.startswith("---"):
            return {}
        meta = yaml.safe_load(text.split("---", 2)[1])
    except (OSError, UnicodeDecodeError, IndexError, yaml.YAMLError):
        return {}
    return meta if isinstance(meta, dict) else {}


def _description(meta: dict[str, Any]) -> str | None:
    value = meta.get("description")
    return str(value).strip()[:MAX_DESCRIPTION] if value else None


def _items(folder: Path, source: str, prefix: str = "") -> Iterator[InventoryItem]:
    for file in sorted(folder.glob("skills/*/SKILL.md")):
        yield InventoryItem(
            name=prefix + file.parent.name,
            kind="skill",
            source=source,
            description=_description(_frontmatter(file)),
        )
    commands = folder / "commands"
    for file in sorted(commands.rglob("*.md")):
        # commands/git/sync.md is /git:sync
        name = ":".join(file.relative_to(commands).with_suffix("").parts)
        yield InventoryItem(
            name=prefix + name,
            kind="command",
            source=source,
            description=_description(_frontmatter(file)),
        )
    for file in sorted(folder.glob("agents/**/*.md")):
        meta = _frontmatter(file)
        name = str(meta.get("name") or "")
        if prefix:
            # In plugins the name is optional and subfolders are part of it
            folders = file.relative_to(folder / "agents").parent.parts
            name = ":".join([*folders, name or file.stem])
        if not name:
            # Notes kept next to the agents
            continue
        yield InventoryItem(
            name=prefix + name,
            kind="agent",
            source=source,
            description=_description(meta),
        )


def _read_json(file: Path) -> dict[str, Any]:
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _enabled_plugins(claude_dir: Path, project: Path | None) -> dict[str, bool]:
    files = [claude_dir / "settings.json"]
    if project:
        files += [project / ".claude/settings.json", project / ".claude/settings.local.json"]
    enabled: dict[str, bool] = {}
    for file in files:
        enabled |= _read_json(file).get("enabledPlugins", {})
    return enabled


def _installs(claude_dir: Path, project: Path | None) -> Iterator[tuple[str, dict[str, Any]]]:
    """Each plugin that applies here, once: the project's own install wins over the user's."""
    installed = _read_json(claude_dir / "plugins/installed_plugins.json").get("plugins", {})
    for plugin_id, installs in installed.items():
        by_scope = {
            install.get("scope"): install
            for install in installs
            if install.get("scope") == "user"
            or (project and Path(install.get("projectPath", "")) == project)
        }
        for scope in ("local", "project", "user"):
            if scope in by_scope:
                yield plugin_id, by_scope[scope]
                break


def scan(claude_dir: Path, project: Path | None) -> Inventory:
    items = list(_items(project / ".claude", "project")) if project else []
    if project is None or project / ".claude" != claude_dir:
        items += _items(claude_dir, "user")

    plugins = []
    enabled = _enabled_plugins(claude_dir, project)
    for plugin_id, install in _installs(claude_dir, project):
        name = plugin_id.partition("@")[0]
        is_enabled = enabled.get(plugin_id) is True
        plugins.append(PluginRead(name=name, version=install.get("version"), is_enabled=is_enabled))
        if is_enabled and install.get("installPath"):
            items += _items(Path(install["installPath"]), name, prefix=f"{name}:")
    return Inventory(plugins=plugins, items=items)
