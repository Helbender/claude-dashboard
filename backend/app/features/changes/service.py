import os
import re
import subprocess
from pathlib import Path

from app.features.changes.schemas import Changes, FileChange

MAX_FILES = 200
MAX_PATCH_CHARS = 30_000
TIMEOUT_SECONDS = 10
# What a repository without commits is compared to
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def _git(folder: Path, *arguments: str) -> str | None:
    """None if git fails: not a repository, no such commit, no git."""
    try:
        result = subprocess.run(
            # A repository's settings can name programs to run: none of them here
            ["git", "-c", "core.fsmonitor=false", "-c", "core.quotePath=false", *arguments],
            cwd=folder,
            # Never holds a lock that a git command of Claude's would trip on
            env=os.environ | {"GIT_OPTIONAL_LOCKS": "0"},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=TIMEOUT_SECONDS,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.decode("utf-8", "replace")


def _count(value: str) -> int | None:
    return int(value) if value.isdecimal() else None


def _parse(diff: str) -> list[FileChange]:
    """`added TAB removed TAB path NUL` for each file, NUL, then the patches in the same order."""
    numbers, _, patches = diff.partition("\0\0")
    # Lines of a patch's content start with a space, + or -
    by_file = re.split(r"^(?=diff --(?:git|cc|combined) )", patches, flags=re.M)[1:]
    files = []
    for line, patch in zip(numbers.split("\0"), by_file, strict=False):
        added, removed, path = line.split("\t", 2)
        files.append(
            FileChange(
                path=path,
                added=_count(added),
                removed=_count(removed),
                patch=patch[:MAX_PATCH_CHARS],
                is_patch_cut=len(patch) > MAX_PATCH_CHARS,
            )
        )
    return files[:MAX_FILES]


def read_changes(folder: Path) -> Changes:
    untracked = _git(folder, "ls-files", "--others", "--exclude-standard", "-z")
    if untracked is None:
        return Changes(is_repository=False, files=[], untracked=[])
    options = ("--numstat", "--patch", "-z", "--relative", "--no-renames", "--no-color")
    safe = ("--no-ext-diff", "--no-textconv", "--ignore-submodules")
    has_commits = _git(folder, "rev-parse", "--verify", "--quiet", "HEAD") is not None
    diff = _git(folder, "diff", *options, *safe, "HEAD" if has_commits else EMPTY_TREE, "--", ".")
    return Changes(
        is_repository=True,
        files=_parse(diff or ""),
        untracked=[path for path in untracked.split("\0") if path][:MAX_FILES],
    )
