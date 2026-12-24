"""Tells an installed `git see` that a newer release exists. It never upgrades anything."""

from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from git_see.cache import cache_dir

URL = "https://pypi.org/pypi/git-see/json"
INTERVAL = 86400
DEADLINE = 1.0  # most that the check may delay the exit, from when it starts
_PIPX_GLOBAL = Path("/opt/pipx")  # where `pipx install --global` puts venvs
_MAX_BYTES = 2 * 1024 * 1024
_VERSION = re.compile(r"[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}")


@dataclass(frozen=True)
class Installation:
    version: str
    command: str


def _pipx_main_package(prefix: Path) -> object:
    try:
        stored = json.loads((prefix / "pipx_metadata.json").read_text(encoding="utf-8"))
        return stored["main_package"]["package"]
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None


def upgrade_command(prefix: Path) -> str | None:
    """The command that upgrades the environment at `prefix`, if it is a lasting installation."""
    # The directory is named after the environment's main package: git-see added to another
    # tool's environment has no upgrade command of its own.
    if (prefix / "uv-receipt.toml").is_file() and prefix.name == "git-see":
        # Unlike `uv tool upgrade`, this also upgrades a pinned or wheel-file installation.
        return "uv tool install git-see@latest"
    # `pipx run` environments carry the same file but live in a cache, not in venvs/.
    if prefix.parent.name == "venvs" and _pipx_main_package(prefix) == "git-see":
        scope = "--global " if _PIPX_GLOBAL in prefix.parents else ""
        return f"pipx upgrade {scope}{shlex.quote(prefix.name)}"
    return None


def _describes_running_code(found: metadata.Distribution) -> bool:
    """Whether the package metadata is that of these files, not of another copy."""
    try:
        return os.path.samefile(str(found.locate_file("git_see/update.py")), __file__)
    except OSError:
        return False


def version() -> str:
    """The version of the running code."""
    try:
        found = metadata.distribution("git-see")
        if _describes_running_code(found):
            # Damaged metadata: None, a KeyError (Python 3.15) or a decoding error.
            recorded: str | None = found.version
            if recorded:
                return recorded
    except (metadata.PackageNotFoundError, KeyError, ValueError):
        pass
    # A checkout or an editable install.
    try:
        text = (Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return "unknown"
    line = re.search(r'^version = "([^"]+)"$', text, re.M)
    return line.group(1) if line and '\nname = "git-see"\n' in text else "unknown"


def installation() -> Installation | None:
    """None for a checkout, an editable install or a temporary environment."""
    try:
        found = metadata.distribution("git-see")
        if not _describes_running_code(found):
            return None
    except metadata.PackageNotFoundError:
        return None
    command = upgrade_command(Path(sys.prefix))
    return Installation(found.version, command) if command else None


def _enabled(repo: Path) -> bool:
    args = ["git", "config", "--type=bool", "--get-all", "see.updateCheck"]
    done = subprocess.run(args, cwd=repo, capture_output=True, text=True, timeout=5)
    if done.returncode == 1:  # not set
        return True
    # Any false wins, so a repository cannot undo the user's global setting.
    return done.returncode == 0 and "false" not in done.stdout.split()


def _version(value: object) -> str | None:
    return value if isinstance(value, str) and _VERSION.fullmatch(value) else None


def _numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _read(path: Path) -> tuple[float, str | None]:
    """When PyPI was last asked and what it answered; (0, None) if that cannot be read."""
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(stored, dict):
            return 0.0, None
        checked = stored.get("checked")
        when = float(checked) if isinstance(checked, (int, float)) else 0.0
    except (OSError, ValueError, OverflowError, RecursionError):
        return 0.0, None
    return when, _version(stored.get("latest"))


def _write(path: Path, checked: float, latest: str | None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # A name of its own, so that runs at the same moment cannot take each other's file.
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump({"checked": checked, "latest": latest}, stream)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _fetch(version: str) -> str | None:
    import urllib.request  # slow to import, and needed once a day

    request = urllib.request.Request(URL, headers={"User-Agent": f"git-see/{version}"})
    with urllib.request.urlopen(request, timeout=DEADLINE) as response:
        body = response.read(_MAX_BYTES)
    return _version(json.loads(body)["info"]["version"])


class Check:
    def __init__(self, installed: Installation, path: Path) -> None:
        self._installed = installed
        self._path = path
        self._deadline = time.monotonic() + DEADLINE
        self._thread: threading.Thread | None = None
        checked, self._latest = _read(path)
        now = time.time()
        if 0 <= now - checked < INTERVAL:
            return
        # Recorded before asking, so that a request cut off at exit is not retried all day.
        _write(path, now, self._latest)
        self._thread = threading.Thread(target=self._ask, args=(now,), daemon=True)
        self._thread.start()

    def _ask(self, now: float) -> None:
        # Whatever goes wrong here, a traceback must not reach the terminal.
        with contextlib.suppress(Exception):
            latest = _fetch(self._installed.version)
            if latest:
                self._latest = latest
                _write(self._path, now, latest)

    def notice(self) -> str | None:
        if self._thread:
            self._thread.join(max(0.0, self._deadline - time.monotonic()))
        current = _version(self._installed.version)
        if not current or not self._latest or _numbers(self._latest) <= _numbers(current):
            return None
        return (
            f"git see: {self._latest} is available (you have {current}). "
            f"Upgrade with: {self._installed.command}"
        )


def start(repo: Path, offline: bool) -> Check | None:
    """Begins the check, if one is wanted. Never raises: the check must not harm the run."""
    if offline:
        return None
    try:
        installed = installation()
        if installed is None or not _enabled(repo):
            return None
        return Check(installed, cache_dir() / "update-check.json")
    except Exception:
        return None


def report(check: Check) -> None:
    """Prints the notice on stderr, if there is one."""
    # Ctrl-C while waiting: the page is already written, so just stop waiting.
    with contextlib.suppress(Exception, KeyboardInterrupt):
        message = check.notice()
        # With stderr closed, print would fall back to stdout.
        if message and sys.stderr is not None:
            try:
                print(message, file=sys.stderr, flush=True)
            except OSError:
                # Python flushes what is left again at exit, and would then exit 120.
                sys.stderr = None
