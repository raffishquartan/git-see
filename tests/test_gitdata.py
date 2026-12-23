from __future__ import annotations

from pathlib import Path

import pytest

from git_see.gitdata import GitError, collect
from tests.conftest import Repo


def test_commits_refs_head_and_files(repo: Repo) -> None:
    root = repo.commit("root")
    repo.git("tag", "-a", "v1", "-m", "v1")
    repo.git("checkout", "-q", "-b", "feat/x")
    side = repo.commit("side\n\nbody line")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "feat/x", "-m", "Merge feat/x")
    history = collect(repo.path)
    merge, second, first = history.commits
    assert merge.parents == [root, side]
    assert merge.files == [("A", "side")]
    assert second.message == "side\n\nbody line"
    assert first.parents == []
    assert first.files == [("A", "root")]
    assert first.author_name == "Alice"
    assert {(r.name, r.kind, r.commit) for r in history.refs} == {
        ("refs/heads/main", "branch", merge.hash),
        ("refs/heads/feat/x", "branch", side),
        ("refs/tags/v1", "tag", root),
    }
    assert (history.head_commit, history.head_branch) == (merge.hash, "refs/heads/main")
    assert history.name == "project"


def test_not_a_repository(tmp_path: Path) -> None:
    with pytest.raises(GitError, match="not a git repository"):
        collect(tmp_path)


def test_no_commits(repo: Repo) -> None:
    with pytest.raises(GitError, match="no commits"):
        collect(repo.path)


def test_unborn_head_with_history(repo: Repo) -> None:
    repo.commit("root")
    repo.git("checkout", "-q", "--orphan", "feat/new")
    history = collect(repo.path)
    assert len(history.commits) == 1
    assert history.head_commit is None


def test_detached_head_commit_is_included(repo: Repo) -> None:
    repo.commit("root")
    repo.git("checkout", "-q", "--detach")
    tip = repo.commit("loose")
    history = collect(repo.path)
    assert history.commits[0].hash == tip
    assert (history.head_commit, history.head_branch) == (tip, None)


def test_bare_repository(repo: Repo, tmp_path: Path) -> None:
    repo.commit("root")
    repo.git("clone", "-q", "--bare", str(repo.path), str(tmp_path / "bare.git"))
    history = collect(tmp_path / "bare.git")
    assert history.name == "bare"
    assert history.commits[0].files == [("A", "root")]


def test_shallow_clone_boundary(repo: Repo, tmp_path: Path) -> None:
    repo.commit("one")
    repo.commit("two")
    repo.git("clone", "-q", "--depth", "1", repo.path.as_uri(), str(tmp_path / "shallow"))
    (commit,) = collect(tmp_path / "shallow").commits
    assert commit.shallow
    assert commit.files is None


def test_hostile_config_and_subdirectory(
    repo: Repo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo.commit("root", "top")
    repo.commit("nested", "sub/nested")
    config = tmp_path / "gitconfig"
    config.write_text("[log]\n showSignature = true\n showRoot = false\n[diff]\n relative = true\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    history = collect(repo.path / "sub")
    assert [c.files for c in history.commits] == [[("A", "sub/nested")], [("A", "top")]]


def test_rename_and_file_cap(repo: Repo) -> None:
    repo.commit("root", "old")
    repo.git("mv", "old", "new")
    repo.git("commit", "-q", "-m", "rename")
    for number in range(503):
        (repo.path / f"f{number}").write_text("x")
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "many")
    many, rename, _ = collect(repo.path).commits
    assert many.files is not None and len(many.files) == 500
    assert many.file_count == 503
    assert rename.files == [("R", "new")]


def test_non_utf8_message(repo: Repo, tmp_path: Path) -> None:
    repo.commit("root")
    message = tmp_path / "message"
    message.write_bytes(b"caf\xe9")
    repo.git("-c", "i18n.commitEncoding=UTF-8", "commit", "-q", "--allow-empty", "-F", str(message))
    assert collect(repo.path).commits[0].message.startswith("caf")


def test_files_unavailable(repo: Repo) -> None:
    repo.commit("root")
    repo.commit("two")
    tree = repo.git("rev-parse", "HEAD~1^{tree}")
    (repo.path / ".git" / "objects" / tree[:2] / tree[2:]).unlink()
    history = collect(repo.path)
    assert len(history.commits) == 2
    assert not history.files_available
    assert all(c.files is None for c in history.commits)


def test_repository_fsmonitor_command_never_runs(repo: Repo, tmp_path: Path) -> None:
    head = repo.commit("root")
    repo.git("update-index", "--add", "--cacheinfo", f"160000,{head},module")
    repo.git("commit", "-q", "-m", "submodule")
    canary = tmp_path / "ran"
    hook = tmp_path / "hook.sh"
    hook.write_text(f"#!/bin/sh\ntouch {canary}\n")
    hook.chmod(0o755)
    repo.git("config", "core.fsmonitor", str(hook))
    collect(repo.path)
    assert not canary.exists()


@pytest.mark.parametrize("separator", ["\u2028", "\u0085"])
def test_ref_names_with_unicode_separators(repo: Repo, separator: str) -> None:
    repo.commit("root")
    repo.git("branch", f"feat/a{separator}b")
    assert f"refs/heads/feat/a{separator}b" in {r.name for r in collect(repo.path).refs}


def test_symbolic_refs_are_kept(repo: Repo) -> None:
    head = repo.commit("root")
    repo.git("update-ref", "refs/remotes/origin/main", head)
    repo.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    refs = {r.name: (r.commit, r.alias_of) for r in collect(repo.path).refs}
    assert refs["refs/remotes/origin/HEAD"] == (head, "refs/remotes/origin/main")


def test_core_worktree_cannot_redirect(repo: Repo, tmp_path: Path) -> None:
    repo.commit("root")
    other = tmp_path / "other"
    other.mkdir()
    repo.git("config", "core.worktree", str(other))
    assert collect(repo.path).name == "project"


@pytest.mark.parametrize(
    "key,value",
    [
        ("diff.orderFile", "/nonexistent"),
        ("diff.renameLimit", "1"),
        ("diff.ignoreSubmodules", "all"),
    ],
)
def test_diff_settings_do_not_change_files(repo: Repo, key: str, value: str) -> None:
    head = repo.commit("root", "one")
    repo.commit("more", "two")
    (repo.path / "one").rename(repo.path / "uno")
    (repo.path / "two").rename(repo.path / "dos")
    (repo.path / "uno").write_text("root changed")
    repo.git("add", "-A")
    repo.git("update-index", "--add", "--cacheinfo", f"160000,{head},module")
    repo.git("commit", "-q", "-m", "move")
    expected = collect(repo.path).commits[0].files
    repo.git("config", key, value)
    assert collect(repo.path).commits[0].files == expected


def test_linked_worktree_uses_the_repository_name(repo: Repo, tmp_path: Path) -> None:
    repo.commit("root")
    repo.git("worktree", "add", "-q", "-b", "feat/w", str(tmp_path / "elsewhere"))
    assert collect(tmp_path / "elsewhere").name == "project"


def test_subject_is_git_subject(repo: Repo) -> None:
    repo.commit("root")
    repo.git("commit", "-q", "--allow-empty", "--cleanup=verbatim", "-m", "\n\none\ntwo\n\nbody")
    assert collect(repo.path).commits[0].subject == "one two"
