import subprocess
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.changes.service import MAX_PATCH_CHARS, read_changes
from app.features.events import service as events_service


def _git(folder: Path, *arguments: str, check: bool = True) -> None:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false")
    subprocess.run(["git", *identity, *arguments], cwd=folder, check=check, capture_output=True)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    app = tmp_path / "app"
    app.mkdir()
    _git(tmp_path, "init", "-b", "main")
    (app / "é um.txt").write_text("um\n", encoding="utf-8")
    (app / "old.txt").write_text("x\n")
    (tmp_path / "outside.txt").write_text("x\n")
    _git(tmp_path, "add", ".")
    return app


async def test_changes_of_a_session(
    client: AsyncClient, session: AsyncSession, repository: Path
) -> None:
    _git(repository, "commit", "-m", "x")
    (repository / "é um.txt").write_text("dois\ndiff --git a b\n", encoding="utf-8", newline="\n")
    (repository / "old.txt").unlink()
    (repository / "image.bin").write_bytes(b"\0\1")
    _git(repository, "add", "image.bin")
    (repository / "new.txt").write_text("PRIVATE")
    (repository.parent / "outside.txt").write_text("y\n")
    await events_service.create_session(session, "s1", str(repository))

    response = await client.get("/api/changes/s1")
    changes = response.json()
    files = {file["path"]: file for file in changes["files"]}
    assert {path: (file["added"], file["removed"]) for path, file in files.items()} == {
        "image.bin": (None, None),
        "old.txt": (0, 1),
        "é um.txt": (2, 1),
    }
    assert "+dois\n+diff --git a b" in files["é um.txt"]["patch"]
    assert "-x" in files["old.txt"]["patch"]
    assert changes["untracked"] == ["new.txt"]
    assert "PRIVATE" not in response.text
    assert (await client.get("/api/changes/unknown")).status_code == 404


def test_repository_without_commits(repository: Path) -> None:
    assert [file.path for file in read_changes(repository).files] == ["old.txt", "é um.txt"]


def test_merge_conflict(repository: Path) -> None:
    file = repository / "old.txt"
    _git(repository, "commit", "-m", "x")
    _git(repository, "checkout", "-b", "other")
    file.write_text("other\n")
    _git(repository, "commit", "-am", "x")
    _git(repository, "checkout", "main")
    file.write_text("main\n")
    _git(repository, "commit", "-am", "x")
    _git(repository, "merge", "other", check=False)
    [change] = read_changes(repository).files
    assert change.path == "old.txt"
    assert "+<<<<<<<" in change.patch


def test_cuts_long_patches(repository: Path) -> None:
    (repository / "old.txt").write_text("x\n" * MAX_PATCH_CHARS)
    change = next(file for file in read_changes(repository).files if file.path == "old.txt")
    assert (len(change.patch), change.is_patch_cut) == (MAX_PATCH_CHARS, True)


def test_does_not_run_programs_the_repository_names(repository: Path) -> None:
    _git(repository, "commit", "-m", "x")
    (repository / "old.txt").write_text("y\n")
    for setting in ("diff.external", "core.fsmonitor"):
        _git(repository, "config", setting, "echo ran > ran.txt; true")
    assert len(read_changes(repository).files) == 1
    assert not list(repository.parent.rglob("ran.txt"))


def test_folder_outside_git_or_gone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert not read_changes(tmp_path).is_repository
    assert not read_changes(tmp_path / "gone").is_repository
