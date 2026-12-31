"""Adds the dashboard's hooks to Claude Code's settings.json, or removes them.

    uv run python -m app.features.events.install_hooks [--port 5000] [--remove]

Every hook is a `command` running curl, not `type: "http"`: SessionStart does not accept http
hooks, and with the API stopped Windows takes about 2 s to refuse a connection, which an http
hook would add to every tool call. A command can run in the background (`async`).
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.features.events.constants import BACKGROUND_EVENTS, FOREGROUND_EVENTS
from app.features.events.dependencies import hook_header

# Identifies our hooks among the user's own
MARKER = "# claude-dashboard"


def _hook(port: int, *, background: bool) -> dict[str, Any]:
    header_file = settings.hook_header_file.as_posix()
    command = (
        f"curl -s -o /dev/null -m {5 if background else 1} --noproxy '*' "
        f"-H @'{header_file}' -H 'Content-Type: application/json' "
        # Set in the dashboard's own terminals; elsewhere it is empty and curl drops the header
        '-H "X-Dashboard-Terminal: $CLAUDE_DASHBOARD_TERMINAL" '
        f"--data-binary @- http://127.0.0.1:{port}/api/events || true {MARKER}"
    )
    hook: dict[str, Any] = {"type": "command", "shell": "bash", "command": command}
    return hook | ({"async": True} if background else {"timeout": 2})


def _is_ours(hook: Any) -> bool:
    return isinstance(hook, dict) and MARKER in str(hook.get("command", ""))


def without_hooks(config: dict[str, Any]) -> dict[str, Any]:
    hooks: dict[str, Any] = {}
    for event, groups in config.get("hooks", {}).items():
        kept = []
        for group in groups:
            others = [hook for hook in group.get("hooks", []) if not _is_ours(hook)]
            if others or not group.get("hooks"):
                kept.append(group | {"hooks": others})
        if kept:
            hooks[event] = kept
    rest = {key: value for key, value in config.items() if key != "hooks"}
    return rest | ({"hooks": hooks} if hooks else {})


def with_hooks(config: dict[str, Any], port: int) -> dict[str, Any]:
    result = without_hooks(config)
    hooks = result.setdefault("hooks", {})
    for event in (*BACKGROUND_EVENTS, *FOREGROUND_EVENTS):
        hook = _hook(port, background=event in BACKGROUND_EVENTS)
        hooks[event] = [*hooks.get(event, []), {"hooks": [hook]}]
    return result


def update_settings(file: Path, *, port: int, remove: bool) -> None:
    config = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    updated = without_hooks(config) if remove else with_hooks(config, port)
    # Later runs would replace the original with a copy that has our hooks
    if file.exists() and MARKER not in file.read_text(encoding="utf-8"):
        shutil.copyfile(file, file.with_name(file.name + ".dashboard-backup"))
    file.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(updated, indent=2, ensure_ascii=False)
    # Replaced in one step, so Claude Code never reads half a file; resolve() keeps symlinks
    temporary = file.with_name(file.name + ".dashboard-tmp")
    temporary.write_text(text + "\n", encoding="utf-8", newline="\n")
    os.replace(temporary, file.resolve())


def main() -> None:
    parser = argparse.ArgumentParser(description="Install the dashboard's Claude Code hooks")
    parser.add_argument("--port", type=int, default=5000, help="port the API listens on")
    parser.add_argument("--remove", action="store_true", help="remove the hooks")
    args = parser.parse_args()
    if not args.remove:
        # Creates the token file curl reads
        hook_header()
    file = settings.claude_config_dir / "settings.json"
    update_settings(file, port=args.port, remove=args.remove)
    sys.stdout.write(f"{'Removed from' if args.remove else 'Installed in'} {file}\n")


if __name__ == "__main__":
    main()
