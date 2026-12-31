import json
import re
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.features.events import service as events_service
from app.features.events.schemas import HookEvent
from tests.helpers import MaxQueries


def _write(file: Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    claude, project = tmp_path / "claude", tmp_path / "app"
    monkeypatch.setattr(settings, "claude_config_dir", claude)
    _write(claude / "skills/pdf/SKILL.md", "---\nname: pdf\ndescription: >-\n  Lê\n  PDFs\n---\n")
    _write(claude / "skills/broken/SKILL.md", "---\ndescription: [\n---\n")
    _write(project / ".claude/commands/git/sync.md", "Sincroniza")
    kit = tmp_path / "kit"
    _write(kit / "skills/review/SKILL.md", "---\ndescription: Revê\n---\n")
    _write(kit / "agents/review.md", "---\ndescription: Agente\n---\n")
    _write(kit / "agents/db/schema.md", "---\nname: schema\n---\n")
    _write(project / ".claude/agents/db/migrar.md", "---\nname: migrator\n---\n")
    _write(project / ".claude/agents/README.md", "Notas")
    installs = [{"scope": "project", "projectPath": str(project), "installPath": str(kit)}]
    _write(
        claude / "plugins/installed_plugins.json",
        json.dumps({"plugins": {"kit@shop": installs, "off@shop": installs}}),
    )
    _write(project / ".claude/settings.json", json.dumps({"enabledPlugins": {"kit@shop": True}}))
    return str(project)


async def _record(session: AsyncSession, cwd: str, event: str, **fields: object) -> None:
    hook = {"session_id": "s1", "cwd": cwd, "hook_event_name": event, **fields}
    await events_service.record(session, HookEvent.model_validate(hook))


async def test_inventory_crosses_disk_with_usage(
    client: AsyncClient, session: AsyncSession, project: str, max_queries: MaxQueries
) -> None:
    await _record(session, project, "UserPromptExpansion", command_name="git:sync")
    await _record(session, project, "UserPromptSubmit", prompt="/git:sync")
    await _record(session, project, "Stop")
    for skill in ("kit:review", "kit:review", "builtin"):
        await _record(
            session, project, "PreToolUse", tool_name="Skill", tool_input={"skill": skill}
        )

    with max_queries(2):
        inventory = (await client.get("/api/inventory", params={"cwd": project})).json()
    items = {i["name"]: i for i in inventory["items"] if i["kind"] != "agent"}
    assert set(items) == {"pdf", "broken", "git:sync", "kit:review", "builtin"}
    assert items["pdf"]["description"] == "Lê PDFs"
    assert items["broken"]["description"] is None
    sync, review = items["git:sync"], items["kit:review"]
    assert (sync["kind"], sync["source"], sync["uses"]) == ("command", "project", 1)
    # Used in an earlier turn, not in the current one
    assert (sync["in_use"], review["in_use"], review["uses"]) == (False, True, 2)
    assert items["builtin"]["source"] == "other"
    assert {p["name"]: p["is_enabled"] for p in inventory["plugins"]} == {"kit": True, "off": False}

    await _record(session, project, "Stop")
    inventory = (await client.get("/api/inventory", params={"cwd": project})).json()
    assert not any(item["in_use"] for item in inventory["items"])


async def test_without_project_shows_only_the_users(client: AsyncClient, project: str) -> None:
    inventory = (await client.get("/api/inventory")).json()
    assert {item["name"] for item in inventory["items"]} == {"pdf", "broken"}


async def test_unknown_project_is_not_read(client: AsyncClient, project: str) -> None:
    res = await client.get("/api/inventory", params={"cwd": project})
    assert (res.status_code, res.json()) == (404, {"message": "Projeto desconhecido"})


async def test_inventory_of_one_session(
    client: AsyncClient, session: AsyncSession, project: str, max_queries: MaxQueries
) -> None:
    review = {"tool_name": "Skill", "tool_input": {"skill": "kit:review"}}
    await _record(session, project, "PreToolUse", **review)
    await _record(session, project, "PreToolUse", session_id="s2", **review)
    await _record(session, project, "PreToolUse", session_id="s2", **review)
    await _record(session, project, "UserPromptExpansion", session_id="s2", command_name="pdf")

    with max_queries(2):
        inventory = (await client.get("/api/inventory", params={"session_id": "s1"})).json()
    uses = {i["name"]: i["uses"] for i in inventory["items"] if i["kind"] != "agent"}
    # Its project's items too, but only its own uses
    assert uses == {"pdf": 0, "broken": 0, "git:sync": 0, "kit:review": 1}
    assert {p["name"]: p["uses"] for p in inventory["plugins"]} == {"kit": 1, "off": 0}

    inventory = (await client.get("/api/inventory", params={"cwd": project})).json()
    assert {p["name"]: p["uses"] for p in inventory["plugins"]} == {"kit": 3, "off": 0}
    assert (await client.get("/api/inventory", params={"session_id": "x"})).status_code == 404


async def test_agents_available_and_running(
    client: AsyncClient, session: AsyncSession, project: str
) -> None:
    async def agents() -> dict[str, tuple[int, bool]]:
        inventory = (await client.get("/api/inventory", params={"session_id": "s1"})).json()
        found = [item for item in inventory["items"] if item["kind"] == "agent"]
        return {item["name"]: (item["uses"], item["in_use"]) for item in found}

    review = {"agent_id": "a1", "agent_type": "kit:review"}
    await _record(session, project, "SubagentStart", **review)
    await _record(session, project, "SubagentStart", agent_id="a2", agent_type="Explore")
    await _record(session, project, "SubagentStop", agent_id="a2", agent_type="Explore")
    # It goes on in the background after the turn
    await _record(session, project, "Stop")
    assert await agents() == {
        "migrator": (0, False),
        "kit:review": (1, True),
        "kit:db:schema": (0, False),
        "Explore": (1, False),
    }
    # The plugin's skill of the same name was not used
    inventory = (await client.get("/api/inventory", params={"session_id": "s1"})).json()
    [skill] = [i for i in inventory["items"] if (i["name"], i["kind"]) == ("kit:review", "skill")]
    assert skill["uses"] == 0
    assert {p["name"]: p["uses"] for p in inventory["plugins"]} == {"kit": 1, "off": 0}

    await _record(session, project, "SubagentStop", **review)
    assert (await agents())["kit:review"] == (1, False)
    # The same agent, resumed
    await _record(session, project, "SubagentStart", **review)
    assert (await agents())["kit:review"] == (2, True)
    await _record(session, project, "SessionEnd")
    assert (await agents())["kit:review"] == (2, False)


async def test_memory_of_the_user_and_of_a_project(
    client: AsyncClient, session: AsyncSession, project: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    claude, app = settings.claude_config_dir, Path(project)
    _write(claude / "CLAUDE.md", "Fala português")
    _write(claude / "projects" / re.sub(r"[^a-zA-Z0-9]", "-", project) / "memory/MEMORY.md", "nota")
    _write(app / "CLAUDE.md", "Regras")
    _write(app / "frontend/CLAUDE.md", "UI")
    _write(app / "README.md", "PRIVATE")

    async def memory(**params: str) -> list[tuple[str, str, str]]:
        files = (await client.get("/api/inventory/memory", params=params)).json()
        return [(file["source"], file["path"], file["text"]) for file in files]

    user = ("user", "CLAUDE.md", "Fala português")
    assert await memory() == [user]
    assert (await client.get("/api/inventory/memory", params={"cwd": project})).status_code == 404
    # A folder the terminal may open in, where Claude never ran
    monkeypatch.setattr(settings, "terminal_dirs", [app])
    assert await memory(cwd=project) == [
        ("project", "CLAUDE.md", "Regras"),
        ("project", "frontend/CLAUDE.md", "UI"),
        ("claude", "MEMORY.md", "nota"),
        user,
    ]
