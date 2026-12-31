"""Reads what Claude Code loads as memory: CLAUDE.md files, rules and the notes Claude keeps."""

import re
from collections.abc import Iterator
from pathlib import Path

from app.features.inventory.schemas import MemoryFile, MemorySource

MAX_CHARS = 100_000


def _read(source: MemorySource, folder: Path, *patterns: str) -> Iterator[MemoryFile]:
    for pattern in patterns:
        for file in sorted(folder.glob(pattern)):
            try:
                text = file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            yield MemoryFile(
                source=source,
                path=file.relative_to(folder).as_posix(),
                text=text[:MAX_CHARS],
                is_cut=len(text) > MAX_CHARS,
            )


def read_memory(claude_dir: Path, project: Path | None) -> list[MemoryFile]:
    files: list[MemoryFile] = []
    if project:
        # ponytail: one level of subfolders; deeper ones need a walk that skips node_modules
        files += _read(
            "project",
            project,
            "CLAUDE.md",
            "CLAUDE.local.md",
            ".claude/CLAUDE.md",
            ".claude/rules/**/*.md",
            "[!.]*/CLAUDE.md",
        )
        # Claude Code names a project's folder after its path
        name = re.sub(r"[^a-zA-Z0-9]", "-", str(project))
        files += _read("claude", claude_dir / "projects" / name / "memory", "**/*.md")
    if project is None or project / ".claude" != claude_dir:
        files += _read("user", claude_dir, "CLAUDE.md", "rules/**/*.md")
    return files
