"""Value objects shared by the collectors and the page builder."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Commit:
    hash: str
    parents: list[str]
    author_name: str
    author_email: str
    author_time: str
    committer_name: str
    committer_email: str
    commit_time: str
    message: str
    #: (status letter, path); None when they could not be read.
    files: list[tuple[str, str]] | None = None
    file_count: int = 0
    shallow: bool = False


@dataclass(frozen=True)
class Ref:
    name: str
    kind: str
    commit: str


@dataclass
class History:
    name: str
    path: Path
    commits: list[Commit]
    refs: list[Ref]
    head_commit: str | None
    head_branch: str | None
    files_available: bool = True
