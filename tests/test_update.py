from __future__ import annotations

import http.client
import io
import json
import os
import subprocess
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
        ("uv-receipt.toml", "tools/other", None),
        ("pipx_metadata.json", "venvs/other", None),
        ("pipx_metadata.json", "venvs/git-see-extras", None),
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
        # git-see-extras is another package; the rest are git-see under some name.
        main = prefix.name if prefix.name in ("other", "git-see-extras") else "git-see"
        (prefix / marker).write_text(json.dumps({"main_package": {"package": main}}))
    assert update.upgrade_command(prefix) == command


@pytest.mark.parametrize("content", ["not json", "[]", "{}", '{"main_package": []}'])
def test_unreadable_pipx_metadata_gives_no_command(content: str, tmp_path: Path) -> None:
    prefix = tmp_path / "venvs" / "git-see"
    prefix.mkdir(parents=True)
    (prefix / "pipx_metadata.json").write_text(content)
    assert update.upgrade_command(prefix) is None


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


def test_global_pipx_install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    prefix = tmp_path / "venvs" / "git-see"
    prefix.mkdir(parents=True)
    (prefix / "pipx_metadata.json").write_text('{"main_package": {"package": "git-see"}}')
    monkeypatch.setattr(update, "_PIPX_GLOBAL", tmp_path)
    assert update.upgrade_command(prefix) == "pipx upgrade --global git-see"


@pytest.mark.usefixtures("installed")
def test_runs_at_the_same_moment_do_not_share_a_temporary_file(
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    cache: Path,
) -> None:
    cache.parent.mkdir(parents=True)
    cache.write_text('{"checked": 0, "latest": "0.5.0"}')
    replace = os.replace
    sources: list[str] = []

    def record(source: str, target: str) -> None:
        sources.append(str(source))
        replace(source, target)

    monkeypatch.setattr(os, "replace", record)
    answer(monkeypatch, release("0.5.0"))
    assert "0.5.0" in run(repo, capsys)
    assert len(set(sources)) == len(sources) == 2
    assert list(cache.parent.iterdir()) == [cache]


@pytest.mark.usefixtures("installed")
def test_failed_cache_write_leaves_nothing_behind(
    repo: Repo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    cache: Path,
) -> None:
    def fail(source: str, target: str) -> None:
        raise OSError("full")

    monkeypatch.setattr(os, "replace", fail)
    requests = answer(monkeypatch, release("0.5.0"))
    assert run(repo, capsys) == ""
    assert requests == []
    assert list(cache.parent.iterdir()) == []


@pytest.mark.usefixtures("installed")
def test_interrupt_while_waiting_is_quiet(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answer(monkeypatch, release("0.5.0"))
    check = update.start(repo.path, offline=False)
    assert check

    def interrupt() -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(check, "notice", interrupt)
    update.report(check)
    assert capsys.readouterr().err == ""


def test_broken_stderr_pipe_keeps_the_exit_status(repo: Repo, tmp_path: Path) -> None:
    repo.commit("root")
    cache = tmp_path / "cache" / "git-see"
    cache.mkdir(parents=True)
    (cache / "update-check.json").write_text(
        json.dumps({"checked": time.time(), "latest": "9.0.0"})
    )
    script = (
        "import sys\n"
        "from git_see import update\n"
        "from git_see.cli import main\n"
        "update.installation = lambda: update.Installation('0.4.0', 'upgrade-me')\n"
        "sys.exit(main(['--no-open']))\n"
    )
    read, write = os.pipe()
    os.close(read)
    try:
        done = subprocess.run(
            [sys.executable, "-c", script],
            cwd=repo.path,
            env={**os.environ, "PYTHONPATH": str(Path(update.__file__).parent.parent)},
            stdout=subprocess.DEVNULL,
            stderr=write,
        )
    finally:
        os.close(write)
    assert done.returncode == 0


def pyproject(root: Path, name: str, version: str) -> Path:
    (root / "pyproject.toml").write_text(f'[project]\nname = "{name}"\nversion = "{version}"\n')
    return root / "git_see" / "update.py"


def recorded(monkeypatch: pytest.MonkeyPatch, path: Path, version: str | None) -> None:
    found = Distribution(path)
    found.version = version  # type: ignore[assignment]
    monkeypatch.setattr(metadata, "distribution", lambda name: found)


def test_version_of_an_installed_copy_needs_no_upgrade_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(update, "upgrade_command", lambda prefix: None)
    recorded(monkeypatch, Path(update.__file__), "7.8.9")
    assert update.version() == "7.8.9"


@pytest.mark.parametrize("own", [True, False])
def test_version_from_pyproject(own: bool, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A checkout beside another installed copy, and metadata that holds no version."""
    monkeypatch.setattr(update, "__file__", str(pyproject(tmp_path, "git-see", "1.2.3")))
    (tmp_path / "git_see").mkdir()
    (tmp_path / "git_see" / "update.py").touch()
    elsewhere = Path(__file__)
    recorded(monkeypatch, Path(update.__file__) if own else elsewhere, None if own else "7.8.9")
    assert update.version() == "1.2.3"


@pytest.mark.parametrize("name", ["something-else", None])
def test_version_unknown(name: str | None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "git_see" / "update.py"
    if name:
        path = pyproject(tmp_path, name, "1.2.3")

    def missing(wanted: str) -> None:
        raise metadata.PackageNotFoundError(wanted)

    monkeypatch.setattr(metadata, "distribution", missing)
    monkeypatch.setattr(update, "__file__", str(path))
    assert update.version() == "unknown"


@pytest.mark.parametrize(
    "error", [KeyError("Version"), UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad byte")]
)
def test_version_of_damaged_metadata_falls_back(
    error: Exception, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class Damaged(Distribution):
        @property
        def version(self) -> str:  # type: ignore[override]
            raise error

    running = pyproject(tmp_path, "git-see", "1.2.3")
    running.parent.mkdir()
    running.touch()
    monkeypatch.setattr(update, "__file__", str(running))
    monkeypatch.setattr(metadata, "distribution", lambda name: Damaged(running))
    assert update.version() == "1.2.3"
