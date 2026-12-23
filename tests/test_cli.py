from __future__ import annotations

import subprocess
import webbrowser
from pathlib import Path

import pytest

from git_see.cli import main
from git_see.prs import PrResult, PrStatus
from tests.conftest import Repo

LAUNCHER = Path(__file__).resolve().parent.parent / "bin" / "git-see"


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    return tmp_path / "cache" / "git-see"


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    urls: list[str] = []

    def record(url: str) -> bool:
        urls.append(url)
        return True

    monkeypatch.setattr(webbrowser, "open", record)
    return urls


def run_in(repo: Repo, monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    monkeypatch.chdir(repo.path)
    return main(list(args))


def test_writes_and_opens(
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    opened: list[str],
    cache: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo.commit("root")
    assert run_in(repo, monkeypatch, "--offline") == 0
    (page,) = cache.glob("project-*.html")
    assert capsys.readouterr().out.strip() == str(page)
    assert opened == [page.as_uri()]


def test_no_open(repo: Repo, monkeypatch: pytest.MonkeyPatch, opened: list[str]) -> None:
    repo.commit("root")
    assert run_in(repo, monkeypatch, "--offline", "--no-open") == 0
    assert opened == []


def test_browser_failure_is_not_fatal(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.commit("root")
    monkeypatch.setattr(webbrowser, "open", lambda url: False)
    assert run_in(repo, monkeypatch, "--offline") == 0
    assert "could not open a browser" in capsys.readouterr().err


@pytest.mark.parametrize("args", [["--nope"]])
def test_usage_errors(args: list[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(args)
    assert exit_info.value.code == 2


def test_not_a_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["--offline"]) == 1
    assert capsys.readouterr().err.startswith("git see: ")


def test_unwritable_cache(
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo.commit("root")
    (tmp_path / "file").write_text("")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "file"))
    assert run_in(repo, monkeypatch, "--offline", "--no-open") == 1
    assert "cannot write" in capsys.readouterr().err


def test_git_runs_the_launcher_through_a_symlink(repo: Repo, tmp_path: Path) -> None:
    repo.commit("root")
    links = tmp_path / "links"
    links.mkdir()
    (links / "git-see").symlink_to(LAUNCHER)
    done = subprocess.run(
        ["sh", "-c", f'PATH="{links}:$PATH" git see --offline --no-open'],
        cwd=repo.path,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip().endswith(".html")


def test_prune_failure_is_only_a_warning(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.commit("root")

    def fail(*args: object) -> None:
        raise PermissionError("locked")

    monkeypatch.setattr("git_see.cli.prune", fail)
    assert run_in(repo, monkeypatch, "--offline", "--no-open") == 0
    assert "could not prune" in capsys.readouterr().err


def test_filters_and_lol_become_the_initial_view(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, cache: Path
) -> None:
    repo.commit("root")
    assert run_in(repo, monkeypatch, "--offline", "--no-open", "--lol", "main", "^HEAD~0") == 0
    (page,) = cache.glob("*.html")
    assert '"initial":{"filter":"main ^HEAD~0","lol":true}' in page.read_text()


def test_unmatched_filter_writes_nothing(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, cache: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.commit("root")
    assert run_in(repo, monkeypatch, "--offline", "--no-open", "*nope*") == 1
    assert "no branch/ref matches: *nope*" in capsys.readouterr().err
    assert not cache.exists()


def test_lol_needs_a_head(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.commit("root")
    repo.git("checkout", "-q", "--orphan", "feat/new")
    assert run_in(repo, monkeypatch, "--offline", "--no-open", "--lol") == 1
    assert "HEAD has no commit" in capsys.readouterr().err


def test_filters_may_follow_an_option(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, cache: Path
) -> None:
    repo.commit("root")
    assert run_in(repo, monkeypatch, "--offline", "main", "--no-open", "HEAD") == 0


def test_no_tag_lookup_after_gh_failed(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, cache: Path
) -> None:
    repo.commit("root")
    repo.git("remote", "add", "origin", "https://github.com/acme/tool")

    def fail(*args: object) -> None:
        raise AssertionError("tags looked up")

    monkeypatch.setattr("git_see.cli.pr_repository", lambda *a, **k: "acme/tool")
    monkeypatch.setattr(
        "git_see.cli.fetch", lambda slug: PrResult(PrStatus.UNAVAILABLE, "timed out")
    )
    monkeypatch.setattr("git_see.cli.pushed_tags", fail)
    assert run_in(repo, monkeypatch, "--no-open") == 0
