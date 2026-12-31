from app.shared.schemas import APISchema


class FileChange(APISchema):
    path: str
    # None: a binary file
    added: int | None
    removed: int | None
    patch: str
    is_patch_cut: bool


class Changes(APISchema):
    """What differs from the last commit in a session's folder."""

    is_repository: bool
    files: list[FileChange]
    # Not in git yet: only their names are read
    untracked: list[str]
