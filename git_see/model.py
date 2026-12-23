"""Value objects shared by the collectors and the page builder."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class RefKind(str, Enum):
    BRANCH = "branch"
    REMOTE = "remote"
    TAG = "tag"
    STASH = "stash"
    OTHER = "other"


@dataclass(frozen=True)
class Commit:
    hash: str
    parents: list[str]
    author_name: str
    author_email: str
    author_time: str
    committer_name: str
    committer_email: str
    commit_time: str
    subject: str
    message: str
    #: (status letter, path); None when they could not be read.
    files: list[tuple[str, str]] | None = None
    file_count: int = 0
    shallow: bool = False


@dataclass(frozen=True)
class Ref:
    name: str
    kind: RefKind
    commit: str
    #: Target ref name when this ref is symbolic.
    alias_of: str = ""
    #: The ref's own object, which differs from `commit` for annotated tags.
    object: str = ""


@dataclass(frozen=True)
class History:
    name: str
    path: Path
    commits: list[Commit]
    refs: list[Ref]
    head_commit: str | None
    head_branch: str | None
    files_available: bool = True
