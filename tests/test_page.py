from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

from git_see.model import Commit, History, Ref, RefKind
from git_see.page import WEB, build_data, render
from git_see.prs import PrResult, PrStatus, PullRequest
from git_see.remote import Remote, Remotes

HOSTILE = "</script><img src=x onerror=alert(1)> <!--\u2028 __DATA__"
BLOCK = r'<script id="data" type="application/json">(.*?)</script>'


def history(message: str = HOSTILE) -> History:
    commit = Commit(
        "a" * 40, [], "A", "a@x", "t1", "C", "c@x", "t2", message, message, [("A", "f")], 1
    )
    ref = Ref("refs/heads/main", RefKind.BRANCH, commit.hash)
    return History("tool", Path("/x/tool"), [commit], [ref], commit.hash, ref.name)


def make(pushed: bool = True, **extra: str) -> dict[str, object]:
    pr = PullRequest(3, "u3", "t", "MERGED", None, "a" * 40, "h", "b" * 40, "main", False)
    return build_data(
        history(),
        Remotes(Remote("origin", "acme/tool"), Remote("upstream", "up/tool")),
        PrResult(PrStatus.OK, items=[pr]),
        pr_slug="acme/tool",
        pushed={"a" * 40: "origin"} if pushed else {},
        tags={"refs/tags/v1": "tagobject"},
        initial_filter=extra.get("initial_filter", ""),
        initial_lol=False,
        trunk=("refs/heads/main", "a" * 40),
        generated_at="2026-01-02T03:04:05+00:00",
    )


def embedded(html: str) -> dict[str, object]:
    found = re.search(BLOCK, html, re.S)
    assert found is not None
    loaded: dict[str, object] = json.loads(found.group(1))
    return loaded


def test_data_round_trips_and_hostile_text_stays_inert() -> None:
    data = make()
    html = render(data)
    assert embedded(html) == json.loads(json.dumps(data))
    assert "<img" not in html
    assert "\u2028" not in html


def test_commit_fields() -> None:
    commits = make(pushed=False)["commits"]
    assert isinstance(commits, list)
    assert commits[0]["on"] is None
    assert commits[0]["pr"] == {"n": 3, "url": "u3"}
    assert commits[0]["files"] == [("A", "f")]


def test_csp_hashes_match_and_nothing_external() -> None:
    html = render(make())
    csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', html)
    assert csp is not None
    assert csp.group(1).startswith("default-src 'none';")
    for tag, directive in (("script", "script-src"), ("style", "style-src")):
        body = re.search(rf"<{tag}>(.*?)</{tag}>", html, re.S)
        assert body is not None
        digest = base64.b64encode(hashlib.sha256(body.group(1).encode()).digest()).decode()
        assert f"{directive} 'sha256-{digest}'" in csp.group(1)
    shell = re.sub(BLOCK, "", html, flags=re.S)
    assert not re.search(r"\s(src|href)=[\"']https?:", shell)


def test_web_sources_avoid_unsafe_constructs() -> None:
    for source in WEB.glob("*"):
        text = source.read_text()
        assert "innerHTML" not in text, source.name
        assert "style=" not in text, source.name


def test_viewer_data() -> None:
    data = make(initial_filter="feat/*")
    assert data["initial"] == {"filter": "feat/*", "lol": False}
    assert data["github"] == {
        "base": "https://github.com/acme/tool",
        "remotes": {
            "origin": "https://github.com/acme/tool",
            "upstream": "https://github.com/up/tool",
        },
        "reason": "",
    }
    assert data["pushedTags"] == []
    commits = data["commits"]
    assert isinstance(commits, list)
    assert commits[0]["on"] == "origin"
