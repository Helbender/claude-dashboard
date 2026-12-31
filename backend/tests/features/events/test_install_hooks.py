import json
from pathlib import Path
from typing import Any

from app.features.events.constants import BACKGROUND_EVENTS, FOREGROUND_EVENTS
from app.features.events.install_hooks import update_settings
from app.features.terminal.service import TERMINAL_VARIABLE

USER_HOOK = {"matcher": "Bash", "hooks": [{"type": "command", "command": "mine"}]}
USER_SETTINGS: dict[str, Any] = {"model": "opus", "hooks": {"PreToolUse": [USER_HOOK]}}


def test_install_twice_then_remove_keeps_the_users_settings(tmp_path: Path) -> None:
    file = tmp_path / "settings.json"
    file.write_text(json.dumps(USER_SETTINGS))
    update_settings(file, port=5000, remove=False)
    update_settings(file, port=5001, remove=False)

    installed = json.loads(file.read_text())
    assert set(installed["hooks"]) == {*BACKGROUND_EVENTS, *FOREGROUND_EVENTS}
    assert installed["hooks"]["PreToolUse"][0] == USER_HOOK
    [_, ours] = installed["hooks"]["PreToolUse"]
    assert ours["hooks"][0]["async"] is True
    assert ":5001/" in ours["hooks"][0]["command"]
    # The variable the terminal sets is the one the hook sends back
    sent = f'"X-Dashboard-Terminal: ${TERMINAL_VARIABLE}"'
    assert sent in ours["hooks"][0]["command"]
    assert installed["model"] == "opus"

    backup = tmp_path / "settings.json.dashboard-backup"
    assert json.loads(backup.read_text()) == USER_SETTINGS

    update_settings(file, port=5001, remove=True)
    assert json.loads(file.read_text()) == USER_SETTINGS
