"""Read history from a local repository. Never fetches and never writes."""

from __future__ import annotations

import os
import subprocess
from dataclasses import replace
from pathlib import Path

from git_see.model import Commit, History, Ref, RefKind

FILE_CAP = 500
_FIELDS = "%H%x00%P%x00%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%s%x00%B"
_FIELD_COUNT = 10
# Flags that override user settings which would otherwise change the output.
_STABLE = ["--no-show-signature", "--no-relative", "--root", "--encoding=UTF-8", "--topo-order"]
_DIFF = ["-O/dev/null", "-l32767", "--ignore-submodules=none"]
# A repository's own fsmonitor setting would otherwise run a command.
_SAFE = ["-c", "core.fsmonitor=false"]


class GitError(Exception):
    """The repository cannot be read; the message is shown to the user."""


def run_git(cwd: Path, *args: str, check: bool = True) -> str:
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C"}
    try:
        done = subprocess.run(["git", *_SAFE, *args], cwd=cwd, env=env, capture_output=True)
    except FileNotFoundError as error:
        raise GitError("git is not installed or the directory does not exist") from error
    if done.returncode != 0:
        if not check:
            return ""
        lines = done.stderr.decode(errors="replace").strip().splitlines()
        raise GitError(lines[0] if lines else f"git {args[0]} failed")
    return done.stdout.decode(errors="replace")


def _locate(cwd: Path) -> tuple[Path, str]:
    """Return the git directory and the repository's display name.

    Everything runs inside the git directory, so `core.worktree` cannot redirect it.
    """
    git_dir = Path(run_git(cwd, "rev-parse", "--absolute-git-dir").strip())
    args = ("rev-parse", "--path-format=absolute", "--git-common-dir")
    common = Path(run_git(git_dir, *args).strip())
    name = common.parent.name if common.name == ".git" else common.name
    return git_dir, name[: -len(".git")] if name.endswith(".git") else name


def _read_commits(root: Path, revisions: list[str]) -> list[Commit]:
    out = run_git(root, "log", *_STABLE, "-z", f"--format={_FIELDS}", *revisions)
    parts = out.split("\0")
    commits = []
    for start in range(0, len(parts) - _FIELD_COUNT + 1, _FIELD_COUNT):
        h, parents, an, ae, at, cn, ce, ct, subject, message = parts[start : start + _FIELD_COUNT]
        body = message.rstrip("\n")
        commits.append(Commit(h, parents.split(), an, ae, at, cn, ce, ct, subject, body))
    return commits


def _is_partial(root: Path) -> bool:
    pattern = r"^remote\..*\.promisor$"
    return bool(run_git(root, "config", "--get-regexp", pattern, check=False).strip())


def _read_files(root: Path, revisions: list[str]) -> dict[str, list[tuple[str, str]]]:
    out = run_git(
        root,
        "log",
        *_STABLE,
        "-z",
        "--format=%x01%H",
        "--name-status",
        "--diff-merges=first-parent",
        *_DIFF,
        "--no-renames" if _is_partial(root) else "-M",
        *revisions,
    )
    files: dict[str, list[tuple[str, str]]] = {}
    current: list[tuple[str, str]] = []
    tokens = iter(out.split("\0"))
    for token in tokens:
        if token.startswith("\x01"):
            current = files.setdefault(token[1:], [])
            continue
        status = token.lstrip("\n")
        if not status:
            continue
        path = next(tokens)
        if status[0] in "RC":
            path = next(tokens)
        current.append((status[0], path))
    return files


def _read_refs(root: Path) -> list[Ref]:
    fields = ("refname", "objecttype", "objectname", "*objecttype", "*objectname", "symref")
    fmt = "%00".join(f"%({name})" for name in fields)
    kinds = {
        "refs/heads/": RefKind.BRANCH,
        "refs/remotes/": RefKind.REMOTE,
        "refs/tags/": RefKind.TAG,
    }
    refs = []
    # Ref names may contain Unicode line separators, so split on newline only.
    for line in run_git(root, "for-each-ref", f"--format={fmt}").split("\n")[:-1]:
        name, kind_of, oid, peeled_kind, peeled, symref = line.split("\0")
        own = oid
        if kind_of == "tag":
            kind_of, oid = peeled_kind, peeled
        if kind_of != "commit":
            continue
        kind = next((k for prefix, k in kinds.items() if name.startswith(prefix)), RefKind.OTHER)
        refs.append(Ref(name, RefKind.STASH if name == "refs/stash" else kind, oid, symref, own))
    return refs


def _shallow_commits(root: Path) -> set[str]:
    path = root / run_git(root, "rev-parse", "--git-path", "shallow").strip()
    return set(path.read_text().split()) if path.is_file() else set()


def _complete(
    commit: Commit, shallow: set[str], files: dict[str, list[tuple[str, str]]] | None
) -> Commit:
    if commit.hash in shallow:
        return replace(commit, shallow=True)
    if files is None:
        return commit
    changed = files.get(commit.hash, [])
    return replace(commit, files=changed[:FILE_CAP], file_count=len(changed))


def collect(cwd: Path) -> History:
    root, name = _locate(cwd)
    head = run_git(root, "rev-parse", "--verify", "-q", "HEAD^{commit}", check=False).strip()
    branch = run_git(root, "symbolic-ref", "-q", "HEAD", check=False).strip()
    revisions = ["--all", *([head] if head else []), "--"]
    commits = _read_commits(root, revisions)
    if not commits:
        raise GitError("this repository has no commits")

    try:
        files: dict[str, list[tuple[str, str]]] | None = _read_files(root, revisions)
    except GitError:
        files = None
    shallow = _shallow_commits(root)
    commits = [_complete(commit, shallow, files) for commit in commits]

    return History(
        name=name,
        path=root,
        commits=commits,
        refs=_read_refs(root),
        head_commit=head or None,
        head_branch=branch or None,
        files_available=files is not None,
    )
