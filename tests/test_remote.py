from __future__ import annotations

from pathlib import Path

import pytest

from git_see.gitdata import collect
from git_see.remote import default_branch, find_remotes, on_remote, parse_url, reachable
from tests.conftest import Repo


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/acme/tool.git",
        "https://someuser@github.com/acme/tool",
        "git@github.com:acme/tool.git",
        "ssh://git@github.com:22/acme/tool.git",
    ],
)
def test_github_urls(url: str) -> None:
    assert parse_url(url) == "acme/tool"


@pytest.mark.parametrize(
    "url",
    [
        "https://gitlab.com/a/b",
        "/tmp/x",
        "https://github.com/a",
        "git@github.com:a/b;c",
        "https://[bad/a/b",
    ],
)
def test_other_urls(url: str) -> None:
    assert parse_url(url) is None


def test_ssh_alias_is_resolved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "ssh"
    fake.write_text("#!/bin/sh\necho 'hostname github.com'\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    assert parse_url("git@work-alias:acme/tool.git") == "acme/tool"


def test_origin_preferred_and_insteadof(repo: Repo) -> None:
    repo.commit("root")
    repo.git("remote", "add", "other", "https://github.com/x/other")
    repo.git("config", "url.https://github.com/.insteadOf", "gh:")
    repo.git("remote", "add", "origin", "gh:acme/tool")
    remotes = find_remotes(repo.path)
    assert remotes.chosen is not None
    assert (remotes.chosen.name, remotes.chosen.slug) == ("origin", "acme/tool")
    assert remotes.upstream is None


def test_no_github_remote_has_a_reason(repo: Repo) -> None:
    remotes = find_remotes(repo.path)
    assert remotes.chosen is None
    assert "github.com" in remotes.reason


def test_on_remote_and_default_branch(repo: Repo) -> None:
    pushed = repo.commit("root")
    repo.git("update-ref", "refs/remotes/origin/main", pushed)
    local = repo.commit("local")
    history = collect(repo.path)
    assert on_remote(repo.path, "origin") == {pushed}
    # Local main is strictly ahead, so the trunk starts at the local tip.
    assert default_branch(repo.path, history, "origin") == ("refs/heads/main", local)


def test_default_branch_diverged_prefers_remote(repo: Repo) -> None:
    repo.commit("root")
    other = repo.git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "theirs")
    repo.git("update-ref", "refs/remotes/origin/main", other)
    repo.commit("mine")
    assert default_branch(repo.path, collect(repo.path), "origin") == (
        "refs/remotes/origin/main",
        other,
    )


def test_reachability_prefers_the_chosen_remote(repo: Repo) -> None:
    both = repo.commit("root")
    repo.git("update-ref", "refs/remotes/origin/main", both)
    theirs = repo.commit("theirs")
    repo.git("update-ref", "refs/remotes/upstream/main", theirs)
    assert reachable(repo.path, ["origin", "upstream"]) == {both: "origin", theirs: "upstream"}


def test_shell_characters_in_an_ssh_host_are_not_resolved() -> None:
    assert parse_url("git@$(id):acme/tool") is None
