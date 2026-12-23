"""Pull requests from `gh`, with commit messages as the fallback."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import Enum

LIMIT = 1000
TIMEOUT = 45.0
_FIELDS = (
    "number,url,title,state,mergedAt,mergeCommit,headRefName,headRefOid,baseRefName,"
    "isCrossRepository"
)
_MERGE = re.compile(r"^Merge pull request #([0-9]{1,9}) from ")
_SQUASH = re.compile(r"\(#([0-9]{1,9})\)$")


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


class PrStatus(str, Enum):
    OK = "ok"
    TRUNCATED = "truncated"
    UNAVAILABLE = "unavailable"
    SKIPPED = "skipped"
    NO_REMOTE = "no-remote"


@dataclass(frozen=True)
class PrResult:
    status: PrStatus
    reason: str = ""
    items: list[PullRequest] = field(default_factory=list)


class GhError(Exception):
    """gh could not give an answer; the message is shown to the user."""


def _gh(args: list[str], timeout: float) -> object:
    try:
        done = subprocess.run(
            ["gh", *args], capture_output=True, text=True, errors="replace", timeout=timeout
        )
    except FileNotFoundError as error:
        raise GhError("gh is not installed") from error
    except OSError as error:
        raise GhError(f"gh cannot be run: {error}") from error
    except subprocess.TimeoutExpired as error:
        raise GhError(f"gh timed out after {timeout:g} s") from error
    if done.returncode != 0:
        lines = done.stderr.strip().splitlines()
        raise GhError(lines[0] if lines else f"gh exited with status {done.returncode}")
    try:
        parsed: object = json.loads(done.stdout)
    except ValueError as error:
        raise GhError("unreadable output from gh") from error
    return parsed


def _text(item: dict[object, object], key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str):
        raise GhError(f"unreadable output from gh: {key}")
    return value


def _parse(item: object) -> PullRequest:
    if not isinstance(item, dict):
        raise GhError("unreadable output from gh")
    number = item.get("number")
    if not isinstance(number, int):
        raise GhError("unreadable output from gh: number")
    url = _text(item, "url")
    if not url.startswith("https://github.com/"):
        raise GhError("unreadable output from gh: url")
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
    """The repository pull requests are opened against: upstream, fork parent, or chosen.

    Raises GhError when the fork lookup fails, rather than silently using the fork.
    """
    if upstream:
        return upstream
    if not ask_gh:
        return chosen
    view = _gh(["repo", "view", f"github.com/{chosen}", "--json", "parent"], TIMEOUT)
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
            raise GhError("unreadable output from gh")
        items = [_parse(item) for item in raw]
    except GhError as error:
        return PrResult(PrStatus.UNAVAILABLE, str(error))
    if len(items) >= limit:
        return PrResult(
            PrStatus.TRUNCATED, f"only the newest {limit} pull requests were read", items
        )
    return PrResult(PrStatus.OK, items=items)


def pushed_tags(slug: str) -> dict[str, str]:
    """Tag ref to object name on GitHub; empty when gh cannot say, so no tag is linked."""
    path = f"repos/{slug}/git/matching-refs/tags"
    args = ["gh", "api", "--hostname", "github.com", "--paginate", path]
    args += ["--jq", ".[] | [.ref, .object.sha] | @tsv"]
    try:
        done = subprocess.run(
            args, capture_output=True, text=True, errors="replace", timeout=TIMEOUT
        )
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if done.returncode != 0:
        return {}
    pairs = (line.split("\t") for line in done.stdout.splitlines())
    return {pair[0]: pair[1] for pair in pairs if len(pair) == 2}


def match(
    commit: str,
    message: str,
    items: Iterable[PullRequest],
    base_url: str | None,
    *,
    on_github: bool = True,
    complete: bool = False,
) -> tuple[int, str] | None:
    """(number, URL) of the pull request a commit merged, or None.

    A number read only from the message is trusted when the commit is on GitHub and no
    complete list from gh contradicts it.
    """
    by_number: dict[int, PullRequest] = {}
    for item in items:
        if item.merge_commit == commit:
            return item.number, item.url
        by_number[item.number] = item
    subject = message.split("\n", 1)[0]
    found = _MERGE.match(subject) or _SQUASH.search(subject)
    if not found or not on_github:
        return None
    number = int(found.group(1))
    if number in by_number:
        return number, by_number[number].url
    return (number, f"{base_url}/pull/{number}") if base_url and not complete else None
