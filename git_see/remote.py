"""Which GitHub repository this is, what is on it, and where the trunk is."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from git_see.gitdata import run_git
from git_see.model import History

_SLUG = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_HOST = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]*$")
_SCP = re.compile(r"^(?:[^/@]+@)?([^/:]+):(?!//)(.+)$")


@dataclass(frozen=True)
class Remote:
    name: str
    slug: str


@dataclass(frozen=True)
class Remotes:
    chosen: Remote | None
    upstream: Remote | None
    reason: str = ""


def _ssh_hostname(host: str) -> str:
    """Resolve an alias from ~/.ssh/config; -G only prints configuration."""
    if not _HOST.match(host):
        return host
    try:
        done = subprocess.run(["ssh", "-G", host], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return host
    for line in done.stdout.splitlines():
        if line.startswith("hostname "):
            return line.split(" ", 1)[1]
    return host


def parse_url(url: str) -> str | None:
    """Return owner/name for a GitHub URL, dropping any credentials."""
    scp = _SCP.match(url)
    if scp:
        host, path, over_ssh = scp.group(1), scp.group(2), True
    else:
        try:
            parts = urlsplit(url)
            host, path, over_ssh = parts.hostname or "", parts.path, parts.scheme == "ssh"
        except ValueError:
            return None
    if host != "github.com" and over_ssh and host:
        host = _ssh_hostname(host)
    if host not in ("github.com", "ssh.github.com"):
        return None
    slug = path.strip("/")
    slug = slug[: -len(".git")] if slug.endswith(".git") else slug
    return slug if _SLUG.match(slug) else None


def find_remotes(root: Path) -> Remotes:
    found: dict[str, Remote] = {}
    for name in run_git(root, "remote").split():
        slug = parse_url(run_git(root, "remote", "get-url", name, check=False).strip())
        if slug:
            found[name] = Remote(name, slug)
    chosen = found.get("origin") or next(iter(found.values()), None)
    reason = "" if chosen else "no remote points at github.com"
    return Remotes(chosen, found.get("upstream"), reason)


def reachable(root: Path, remotes: list[str]) -> dict[str, str]:
    """Commit to the first of `remotes` whose tracking refs reach it."""
    found: dict[str, str] = {}
    for remote in remotes:
        for commit in on_remote(root, remote):
            found.setdefault(commit, remote)
    return found


def on_remote(root: Path, remote: str) -> set[str]:
    return set(run_git(root, "rev-list", f"--remotes={remote}/*", "--").split())


def default_branch(root: Path, history: History, remote: str | None) -> tuple[str, str] | None:
    """(ref, commit) whose first-parent chain is drawn in the leftmost column."""
    commits = {ref.name: ref.commit for ref in history.refs}
    if remote:
        prefix = f"refs/remotes/{remote}/"
        target = run_git(root, "symbolic-ref", "-q", f"{prefix}HEAD", check=False).strip()
        for ref in (target, f"{prefix}main", f"{prefix}master"):
            if ref not in commits:
                continue
            local = "refs/heads/" + ref[len(prefix) :]
            if local in commits and commits[local] != commits[ref]:
                behind = run_git(root, "rev-list", "--count", f"{commits[local]}..{commits[ref]}")
                if behind.strip() == "0":
                    return local, commits[local]
            return ref, commits[ref]
    for ref in ("refs/heads/main", "refs/heads/master"):
        if ref in commits:
            return ref, commits[ref]
    return ("HEAD", history.head_commit) if history.head_commit else None
