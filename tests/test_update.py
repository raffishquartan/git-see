from __future__ import annotations

import http.client
import io
import json
import sys
import threading
import time
import urllib.request
from importlib import metadata
from pathlib import Path

import pytest

from git_see import update
from tests.conftest import Repo

UV = "uv tool install git-see@latest"


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    return tmp_path / "cache" / "git-see" / "update-check.json"


@pytest.fixture
def installed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(update, "installation", lambda: update.Installation("0.4.0", UV))


def answer(monkeypatch: pytest.MonkeyPatch, body: bytes) -> list[urllib.request.Request]:
    requests: list[urllib.request.Request] = []

    def urlopen(request: urllib.request.Request, timeout: float) -> io.BytesIO:
        requests.append(request)
        return io.BytesIO(body)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return requests


def release(version: object) -> bytes:
    return json.dumps({"info": {"version": version}}).encode()


def run(repo: Repo, capsys: pytest.CaptureFixture[str], offline: bool = False) -> str:
    check = update.start(repo.path, offline)
    if check:
        update.report(check)
    captured = capsys.readouterr()
    assert captured.out == ""
    return captured.err


@pytest.mark.usefixtures("installed")
def test_newer_release_is_reported(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    requests = answer(monkeypatch, release("0.10.0"))
    assert run(repo, capsys) == (
        f"git see: 0.10.0 is available (you have 0.4.0). Upgrade with: {UV}\n"
    )
    (request,) = requests
    assert request.full_url == "https://pypi.org/pypi/git-see/json"
    assert request.header_items() == [("User-agent", "git-see/0.4.0")]


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("latest", ["0.4.0", "0.3.9"])
def test_not_newer_is_silent(
    latest: str,
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    answer(monkeypatch, release(latest))
    assert run(repo, capsys) == ""


@pytest.mark.usefixtures("installed")
def test_asks_once_a_day_and_keeps_the_answer(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cache: Path
) -> None:
    requests = answer(monkeypatch, release("0.5.0"))
    assert "0.5.0" in run(repo, capsys)
    assert "0.5.0" in run(repo, capsys)
    assert len(requests) == 1
    assert cache.parent.stat().st_mode & 0o777 == 0o700
    tomorrow = time.time() + update.INTERVAL + 1
    monkeypatch.setattr(time, "time", lambda: tomorrow)
    assert "0.5.0" in run(repo, capsys)
    assert len(requests) == 2


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    "error",
    [OSError("unreachable"), http.client.IncompleteRead(b""), ValueError("bad proxy")],
)
def test_failed_request_is_silent_and_not_repeated(
    error: Exception,
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[int] = []

    def fail(*args: object, **kwargs: object) -> None:
        calls.append(1)
        raise error

    monkeypatch.setattr(urllib.request, "urlopen", fail)
    assert run(repo, capsys) == ""
    assert run(repo, capsys) == ""
    assert calls == [1]


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"[]",
        b"{}",
        b'{"info": []}',
        b"[" * 100_000,
        release(5),
        release("1.0.0rc1"),
        release("1.0.0\n"),
        release("9" * 5000 + ".0.0"),
        release("\x1b[2J9.0.0"),
    ],
)
def test_unreadable_answer_is_silent(
    body: bytes,
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    answer(monkeypatch, body)
    assert run(repo, capsys) == ""


@pytest.mark.usefixtures("installed")
def test_failed_request_keeps_the_known_version(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cache: Path
) -> None:
    cache.parent.mkdir(parents=True)
    cache.write_text('{"checked": 0, "latest": "0.5.0"}')
    answer(monkeypatch, b"not json")
    assert "0.5.0" in run(repo, capsys)
    assert "0.5.0" in run(repo, capsys)


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    "content",
    [
        "not json",
        "[]",
        '{"checked": true}',
        '{"checked": 1' + "0" * 400 + "}",
        '{"checked": 99999999999, "latest": "9.0.0"}',
        '{"checked": 0, "latest": "\\u001b[2J"}',
    ],
)
def test_corrupt_or_future_cache_is_stale(
    content: str,
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    cache: Path,
) -> None:
    cache.parent.mkdir(parents=True)
    cache.write_text(content)
    requests = answer(monkeypatch, release("0.5.0"))
    assert "0.5.0" in run(repo, capsys)
    assert len(requests) == 1


@pytest.mark.usefixtures("installed")
def test_no_request_when_the_attempt_cannot_be_recorded(
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    (tmp_path / "file").write_text("")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "file"))
    requests = answer(monkeypatch, release("0.5.0"))
    assert run(repo, capsys) == ""
    assert requests == []


@pytest.mark.usefixtures("installed")
def test_slow_answer_is_abandoned_after_the_deadline(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    released = threading.Event()

    def hang(*args: object, **kwargs: object) -> None:
        released.wait(30)
        raise OSError("too late")

    monkeypatch.setattr(urllib.request, "urlopen", hang)
    monkeypatch.setattr(update, "DEADLINE", 0.05)
    began = time.monotonic()
    try:
        assert run(repo, capsys) == ""
        assert time.monotonic() - began < 5
    finally:
        released.set()


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("value", ["false", "off", "maybe"])
def test_turned_off_in_git_settings(
    value: str,
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo.git("config", "see.updateCheck", value)
    requests = answer(monkeypatch, release("0.5.0"))
    assert run(repo, capsys) == ""
    assert requests == []


@pytest.mark.usefixtures("installed")
def test_repository_cannot_turn_it_back_on(
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    config = tmp_path / "gitconfig"
    config.write_text("[see]\n\tupdateCheck = false\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    repo.git("config", "see.updateCheck", "true")
    requests = answer(monkeypatch, release("0.5.0"))
    assert run(repo, capsys) == ""
    assert requests == []


@pytest.mark.usefixtures("installed")
def test_true_leaves_it_on(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.git("config", "see.updateCheck", "true")
    answer(monkeypatch, release("0.5.0"))
    assert "0.5.0" in run(repo, capsys)


@pytest.mark.usefixtures("installed")
def test_offline_makes_no_request_and_no_notice(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], cache: Path
) -> None:
    cache.parent.mkdir(parents=True)
    cache.write_text('{"checked": 0, "latest": "9.0.0"}')
    requests = answer(monkeypatch, release("9.0.0"))
    assert run(repo, capsys, offline=True) == ""
    assert requests == []


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("stream", [None, "closed"])
def test_unusable_stderr(
    stream: str | None,
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    answer(monkeypatch, release("0.5.0"))
    check = update.start(repo.path, offline=False)
    assert check
    broken = None
    if stream:
        broken = io.StringIO()
        broken.close()
    with monkeypatch.context() as patched:
        patched.setattr(sys, "stderr", broken)
        update.report(check)
    assert capsys.readouterr().out == ""


def test_broken_metadata_is_silent(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail() -> None:
        raise KeyError("Version")

    monkeypatch.setattr(update, "installation", fail)
    assert run(repo, capsys) == ""


@pytest.mark.parametrize(
    ("marker", "directory", "command"),
    [
        ("uv-receipt.toml", "tools/git-see", UV),
        ("pipx_metadata.json", "venvs/git-see", "pipx upgrade git-see"),
        ("pipx_metadata.json", "venvs/git-see@old", "pipx upgrade git-see@old"),
        ("pipx_metadata.json", ".cache/0f1e2d", None),
        (None, "archive-v0/abc", None),
    ],
)
def test_upgrade_command(
    marker: str | None, directory: str, command: str | None, tmp_path: Path
) -> None:
    prefix = tmp_path / directory
    prefix.mkdir(parents=True)
    if marker:
        (prefix / marker).write_text("")
    assert update.upgrade_command(prefix) == command


class Distribution:
    version = "0.4.0"

    def __init__(self, recorded: Path) -> None:
        self.recorded = recorded

    def locate_file(self, path: str) -> Path:
        return self.recorded


def test_installed_only_when_the_running_file_is_the_recorded_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(update, "upgrade_command", lambda prefix: UV)
    monkeypatch.setattr(metadata, "distribution", lambda name: Distribution(Path(update.__file__)))
    assert update.installation() == update.Installation("0.4.0", UV)
    for elsewhere in (tmp_path / "missing.py", Path(__file__)):
        monkeypatch.setattr(metadata, "distribution", lambda name, p=elsewhere: Distribution(p))
        assert update.installation() is None


def test_not_installed_at_all(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(name: str) -> None:
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(metadata, "distribution", missing)
    assert update.installation() is None
