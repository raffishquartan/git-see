"""Turn collected history into one self-contained HTML document."""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from git_see.model import Commit, History
from git_see.prs import PrResult, PrStatus, match
from git_see.remote import Remotes

WEB = Path(__file__).parent / "web"
_SCRIPTS = ("layout.js", "filter.js", "state.js", "threads.js", "view.js", "app.js")
_ESCAPES = {
    "<": "\\u003c",
    ">": "\\u003e",
    "&": "\\u0026",
    "\u2028": "\\u2028",
    "\u2029": "\\u2029",
}


def _commit(
    commit: Commit, pushed: dict[str, str], prs: PrResult, pr_base: str | None
) -> dict[str, object]:
    found = match(
        commit.hash,
        commit.subject,
        prs.items,
        pr_base,
        on_github=commit.hash in pushed,
        complete=prs.status is PrStatus.OK,
    )
    return {
        "h": commit.hash,
        "p": commit.parents,
        "an": commit.author_name,
        "ae": commit.author_email,
        "at": commit.author_time,
        "cn": commit.committer_name,
        "ce": commit.committer_email,
        "ct": commit.commit_time,
        "s": commit.subject,
        "m": commit.message,
        "files": commit.files,
        "n": commit.file_count,
        "shallow": commit.shallow,
        "on": pushed.get(commit.hash),
        "pr": {"n": found[0], "url": found[1]} if found else None,
    }


def build_data(
    history: History,
    remotes: Remotes,
    prs: PrResult,
    *,
    pr_slug: str | None,
    pushed: dict[str, str],
    tags: dict[str, str],
    initial_filter: str,
    initial_lol: bool,
    trunk: tuple[str, str] | None,
    generated_at: str,
) -> dict[str, object]:
    pr_base = f"https://github.com/{pr_slug}" if pr_slug else None
    chosen = remotes.chosen
    urls = {
        remote.name: f"https://github.com/{remote.slug}"
        for remote in (chosen, remotes.upstream)
        if remote
    }
    return {
        "repo": history.name,
        "generatedAt": generated_at,
        "head": {"commit": history.head_commit, "branch": history.head_branch},
        "trunk": {"ref": trunk[0], "commit": trunk[1]} if trunk else None,
        "refs": [asdict(ref) for ref in history.refs],
        "github": {
            "base": f"https://github.com/{chosen.slug}" if chosen else None,
            "remotes": urls,
            "reason": remotes.reason,
        },
        "prs": {
            "status": prs.status,
            "reason": prs.reason,
            "repository": pr_slug,
            "items": [
                {
                    "number": item.number,
                    "url": item.url,
                    "title": item.title,
                    "state": item.state,
                    "mergedAt": item.merged_at,
                    "mergeCommit": item.merge_commit,
                    "head": item.head,
                    "headCommit": item.head_commit,
                    "base": item.base,
                    "crossRepository": item.cross_repository,
                }
                for item in prs.items
            ],
        },
        "filesAvailable": history.files_available,
        "initial": {"filter": initial_filter, "lol": initial_lol},
        "pushedTags": [r.name for r in history.refs if tags.get(r.name) == r.object],
        "commits": [_commit(c, pushed, prs, pr_base) for c in history.commits],
    }


def _hash(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def render(data: dict[str, object]) -> str:
    script = "".join((WEB / name).read_text(encoding="utf-8") for name in _SCRIPTS)
    style = (WEB / "style.css").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for raw, escaped in _ESCAPES.items():
        payload = payload.replace(raw, escaped)
    csp = f"default-src 'none'; script-src {_hash(script)}; style-src {_hash(style)}"
    shell = (WEB / "template.html").read_text(encoding="utf-8")
    # The data is substituted last so that its text is never scanned for placeholders.
    for name, value in (("__CSP__", csp), ("__STYLE__", style), ("__SCRIPT__", script)):
        shell = shell.replace(name, value)
    before, after = shell.split("__DATA__")
    return before + payload + after
