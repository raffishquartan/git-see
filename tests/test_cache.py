from __future__ import annotations

import os
import stat
import time
from pathlib import Path

import pytest

from git_see.cache import cache_dir, prune, write_page

NOW = time.time()


def aged(directory: Path, name: str, days: int) -> Path:
    path = directory / name
    path.write_text("x")
    os.utime(path, (NOW - days * 86400,) * 2)
    return path


def test_cache_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert cache_dir() == tmp_path / "git-see"


def test_prune_only_old_pages(tmp_path: Path) -> None:
    old = aged(tmp_path, "a-0123abcd-2026.01.01-000000-000001.html", 31)
    new = aged(tmp_path, "a-0123abcd-2026.01.03-000000-000001.html", 29)
    other = aged(tmp_path, "notes.html", 90)
    prune(tmp_path, NOW)
    assert (old.exists(), new.exists(), other.exists()) == (False, True, True)


def test_write_is_private_and_unique(tmp_path: Path) -> None:
    directory = tmp_path / "git-see"
    first = write_page(directory, "my repo/!", "/x/y", "one")
    second = write_page(directory, "my repo/!", "/x/y", "two")
    assert first != second
    assert first.read_text() == "one"
    assert stat.S_IMODE(first.stat().st_mode) == 0o600
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    prune(directory, NOW + 40 * 86400)
    assert not first.exists()


def test_unwritable_leaves_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError, match="disk full"):
        write_page(tmp_path / "c", "r", "/r", "x")
    assert list((tmp_path / "c").iterdir()) == []
