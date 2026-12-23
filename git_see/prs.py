"""Pull requests from `gh`, with commit messages as the fallback."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass, field

LIMIT = 1000
TIMEOUT = 45.0
_FIELDS = (
    "number,url,title,state,mergedAt,mergeCommit,headRefName,headRefOid,baseRefName,"
    "isCrossRepository"
)
_MERGE = re.compile(r"^Merge pull request #(\d+) from ")
_SQUASH = re.compile(r"\(#(\d+)\)$")


@dataclass(frozen=True)
class PullRequest:
    number: int
    url: str
    title: str
    state: str
    merged_at: str | None
    merge_commit: str | None
    head: str
    head_commit: str
    base: str
    cross_repository: bool


@dataclass(frozen=True)
class PrResult:
    status: str  # ok | truncated | unavailable | skipped | no-remote
    reason: str = ""
    items: list[PullRequest] = field(default_factory=list)


class _GhError(Exception):
    pass


def _gh(args: list[str], timeout: float) -> object:
    try:
        done = subprocess.run(
            ["gh", *args], capture_output=True, text=True, errors="replace", timeout=timeout
        )
    except FileNotFoundError as error:
        raise _GhError("gh is not installed") from error
    except subprocess.TimeoutExpired as error:
        raise _GhError(f"gh timed out after {timeout:g} s") from error
    if done.returncode != 0:
        lines = done.stderr.strip().splitlines()
        raise _GhError(lines[0] if lines else f"gh exited with status {done.returncode}")
    try:
        parsed: object = json.loads(done.stdout)
    except ValueError as error:
        raise _GhError("unreadable output from gh") from error
    return parsed


def _text(item: dict[object, object], key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str):
        raise _GhError(f"unreadable output from gh: {key}")
    return value


def _parse(item: object) -> PullRequest:
    if not isinstance(item, dict):
        raise _GhError("unreadable output from gh")
    number = item.get("number")
    if not isinstance(number, int):
        raise _GhError("unreadable output from gh: number")
    url = _text(item, "url")
    if not url.startswith("https://github.com/"):
        raise _GhError("unreadable output from gh: url")
    merge = item.get("mergeCommit")
    merged_at = item.get("mergedAt")
    return PullRequest(
        number=number,
        url=url,
        title=_text(item, "title"),
        state=_text(item, "state"),
        merged_at=merged_at if isinstance(merged_at, str) else None,
        merge_commit=_text(merge, "oid") if isinstance(merge, dict) else None,
        head=_text(item, "headRefName"),
        head_commit=_text(item, "headRefOid"),
        base=_text(item, "baseRefName"),
        cross_repository=item.get("isCrossRepository") is True,
    )


def pr_repository(chosen: str, upstream: str | None, ask_gh: bool) -> str:
    """The repository pull requests are opened against: upstream, fork parent, or chosen."""
    if upstream:
        return upstream
    if not ask_gh:
        return chosen
    try:
        view = _gh(["repo", "view", f"github.com/{chosen}", "--json", "parent"], TIMEOUT)
    except _GhError:
        return chosen  # the following `gh pr list` reports why gh is unusable
    parent = view.get("parent") if isinstance(view, dict) else None
    if isinstance(parent, dict):
        owner, name = parent.get("owner"), parent.get("name")
        if isinstance(owner, dict) and isinstance(owner.get("login"), str) and name:
            return f"{owner['login']}/{name}"
    return chosen


def fetch(slug: str, limit: int = LIMIT, timeout: float = TIMEOUT) -> PrResult:
    args = ["pr", "list", "--repo", f"github.com/{slug}", "--state", "all"]
    args += ["--limit", str(limit), "--json", _FIELDS]
    try:
        raw = _gh(args, timeout)
        if not isinstance(raw, list):
            raise _GhError("unreadable output from gh")
        items = [_parse(item) for item in raw]
    except _GhError as error:
        return PrResult("unavailable", str(error))
    if len(items) >= limit:
        return PrResult("truncated", f"only the newest {limit} pull requests were read", items)
    return PrResult("ok", items=items)


def match(
    commit: str, message: str, items: Iterable[PullRequest], base_url: str | None
) -> tuple[int, str] | None:
    """(number, URL) of the pull request a commit merged, or None."""
    by_number: dict[int, PullRequest] = {}
    for item in items:
        if item.merge_commit == commit:
            return item.number, item.url
        by_number[item.number] = item
    subject = message.split("\n", 1)[0]
    found = _MERGE.match(subject) or _SQUASH.search(subject)
    if not found:
        return None
    number = int(found.group(1))
    if number in by_number:
        return number, by_number[number].url
    return (number, f"{base_url}/pull/{number}") if base_url else None
