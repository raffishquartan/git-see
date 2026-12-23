from __future__ import annotations

import json
from pathlib import Path

import pytest

from git_see.prs import GhError, PullRequest, fetch, match, pr_repository, pushed_tags


def fake_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    script = tmp_path / "gh"
    script.write_text(f"#!/bin/sh\n{body}\n")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/bin:/usr/bin")


def item(number: int, **extra: object) -> dict[str, object]:
    return {
        "number": number,
        "url": f"https://github.com/acme/tool/pull/{number}",
        "title": "t",
        "state": "MERGED",
        "mergedAt": "2026-01-01T00:00:00Z",
        "mergeCommit": {"oid": "a" * 40},
        "headRefName": "feat/x",
        "headRefOid": "b" * 40,
        "baseRefName": "main",
        "isCrossRepository": False,
        **extra,
    }


def test_fetch_ok(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "out.json").write_text(json.dumps([item(1), item(2, mergeCommit=None)]))
    fake_gh(tmp_path, monkeypatch, f"cat {tmp_path}/out.json")
    result = fetch("acme/tool")
    assert result.status == "ok"
    assert result.items
    assert result.items[0].merge_commit == "a" * 40
    assert result.items[1].merge_commit is None


def test_fetch_truncated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "out.json").write_text(json.dumps([item(1), item(2)]))
    fake_gh(tmp_path, monkeypatch, f"cat {tmp_path}/out.json")
    assert fetch("acme/tool", limit=2).status == "truncated"


@pytest.mark.parametrize(
    "body,reason",
    [
        ("echo 'not logged in' >&2; exit 4", "not logged in"),
        ("echo garbage", "unreadable"),
        ("echo '{}'", "unreadable"),
        ('echo \'[{"number": "x"}]\'', "unreadable"),
        ("exec sleep 5", "timed out"),
    ],
)
def test_fetch_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str, reason: str
) -> None:
    fake_gh(tmp_path, monkeypatch, body)
    result = fetch("acme/tool", timeout=0.5)
    assert result.status == "unavailable"
    assert reason in result.reason
    assert result.items == []


def test_gh_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    assert "not installed" in fetch("acme/tool").reason


def test_repository_choice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_gh(
        tmp_path,
        monkeypatch,
        'echo \'{"parent": {"owner": {"login": "up"}, "name": "tool"}}\'',
    )
    assert pr_repository("me/tool", "real/tool", ask_gh=True) == "real/tool"
    assert pr_repository("me/tool", None, ask_gh=True) == "up/tool"
    assert pr_repository("me/tool", None, ask_gh=False) == "me/tool"


def test_match_merge_commit_first_then_message() -> None:
    pr = PullRequest(7, "u7", "t", "MERGED", None, "c1", "h", "o", "main", False)
    base = "https://github.com/acme/tool"
    assert match("c1", "squashed, no number", [pr], base) == (7, "u7")
    assert match("c2", "Merge pull request #9 from a/b", [pr], base) == (9, f"{base}/pull/9")
    assert match("c3", "feat: thing (#7)\n\nbody", [pr], base) == (7, "u7")
    assert match("c4", "close the hole (PR 232 review)", [pr], base) is None
    assert match("c5", "Merge pull request #9 from a/b", [], None) is None


def test_message_numbers_need_github_and_a_complete_list_to_agree() -> None:
    base = "https://github.com/acme/tool"
    merge = "Merge pull request #9 from a/b"
    pr = PullRequest(7, "u7", "t", "MERGED", None, "c1", "h", "o", "main", False)
    assert match("c2", merge, [pr], base, on_github=False) is None
    assert match("c2", merge, [pr], base, complete=True) is None
    assert match("c3", "x (#7)", [pr], base, on_github=False) is None
    assert match("c1", "anything", [pr], base, on_github=False) == (7, "u7")


def test_huge_number_is_ignored() -> None:
    assert match("c", "x (#" + "9" * 5000 + ")", [], "https://github.com/a/b") is None


def test_gh_not_executable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "gh").write_text("#!/bin/sh\n")
    monkeypatch.setenv("PATH", str(tmp_path))
    assert fetch("acme/tool").status == "unavailable"


def test_failed_parent_lookup_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_gh(tmp_path, monkeypatch, "echo boom >&2; exit 1")
    with pytest.raises(GhError, match="boom"):
        pr_repository("me/tool", None, ask_gh=True)


def test_pushed_tags(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_gh(tmp_path, monkeypatch, "printf 'refs/tags/v1\\taaa\\nrefs/tags/v2\\tbbb\\n'")
    assert pushed_tags("acme/tool") == {"refs/tags/v1": "aaa", "refs/tags/v2": "bbb"}


def test_pushed_tags_failure_links_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_gh(tmp_path, monkeypatch, "exit 1")
    assert pushed_tags("acme/tool") == {}
