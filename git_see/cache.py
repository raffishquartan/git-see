"""The private, self-pruning page cache."""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

MAX_AGE_SECONDS = 30 * 86400
_PAGE = re.compile(r"^.+-[0-9a-f]{8}-\d{4}\.\d{2}\.\d{2}-\d{6}-\d{6}\.html$")


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME")
    return (Path(base) if base else Path.home() / ".cache") / "git-see"


def prune(directory: Path, now: float) -> None:
    for path in directory.iterdir():
        if not _PAGE.match(path.name):
            continue
        # Another run may delete the same page first.
        with contextlib.suppress(FileNotFoundError):
            if now - path.stat().st_mtime > MAX_AGE_SECONDS:
                path.unlink()


def write_page(directory: Path, repo_name: str, repo_path: str, content: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    directory.chmod(0o700)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", repo_name) or "repo"
    digest = hashlib.sha256(repo_path.encode(errors="surrogateescape")).hexdigest()[:8]
    stamp = datetime.now().strftime("%Y.%m.%d-%H%M%S-%f")
    target = directory / f"{safe}-{digest}-{stamp}.html"
    handle, temporary = tempfile.mkstemp(dir=directory, suffix=".tmp")  # created 0600
    try:
        with os.fdopen(handle, "w", encoding="utf-8", errors="replace") as stream:
            stream.write(content)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return target
