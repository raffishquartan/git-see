"""Builds the package as it would be published and installs it. Needs uv and network access."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

import pytest

from tests.conftest import Repo

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ("pyproject.toml", "README.md", "LICENSE", ".gitignore")
DECOYS = ("tests/README.md", "openspec/git_see/notes.txt", "cc-sessions/LICENSE", "uv.lock")


def program_files() -> set[str]:
    return {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "git_see").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }


def version() -> str:
    found = re.search(r'^version = "([^"]+)"$', (ROOT / "pyproject.toml").read_text(), re.M)
    assert found
    return found.group(1)


@pytest.fixture(scope="module")
def dist(tmp_path_factory: pytest.TempPathFactory) -> Path:
    tree = tmp_path_factory.mktemp("tree")
    shutil.copytree(
        ROOT / "git_see", tree / "git_see", ignore=shutil.ignore_patterns("__pycache__")
    )
    for name in SHIPPED:
        shutil.copy(ROOT / name, tree / name)
    for name in DECOYS:
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text("not for publication")
    subprocess.run(["uv", "build", "--quiet"], cwd=tree, check=True)
    return tree / "dist"


def test_wheel_holds_only_the_program(dist: Path) -> None:
    info = f"git_see-{version()}.dist-info/"
    with zipfile.ZipFile(dist / f"git_see-{version()}-py3-none-any.whl") as wheel:
        names = set(wheel.namelist())
        metadata = wheel.read(info + "METADATA").decode()
    assert {n for n in names if not n.startswith(info)} == program_files()
    assert info + "licenses/LICENSE" in names
    headers = metadata.split("\n\n", 1)[0].splitlines()
    assert "License-Expression: MIT" in headers
    assert "Author: git-see contributors" in headers
    assert "Requires-Python: >=3.9" in headers
    assert not [h for h in headers if "@" in h or h.startswith(("Requires-Dist", "Project-URL"))]


def test_sdist_holds_only_what_is_published(dist: Path) -> None:
    with tarfile.open(dist / f"git_see-{version()}.tar.gz") as sdist:
        names = {m.name.split("/", 1)[1] for m in sdist.getmembers() if m.isfile()}
    assert names == program_files() | set(SHIPPED) | {"PKG-INFO"}


def test_installed_command_generates_a_page(dist: Path, repo: Repo, tmp_path: Path) -> None:
    repo.commit("first")
    venv = tmp_path / "venv"
    wheel = next(dist.glob("*.whl"))
    subprocess.run(["uv", "venv", "--quiet", "--python", sys.executable, str(venv)], check=True)
    subprocess.run(
        ["uv", "pip", "install", "--quiet", "--python", str(venv / "bin/python"), str(wheel)],
        check=True,
    )
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PATH"] = f"{venv / 'bin'}{os.pathsep}{env['PATH']}"
    env["XDG_CACHE_HOME"] = str(tmp_path / "cache")
    run = subprocess.run(
        ["git", "see", "--no-open", "--offline"],
        cwd=repo.path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    page = Path(run.stdout.strip().splitlines()[-1]).read_text(encoding="utf-8")
    assert '"first' in page
    # One line from each of the installed stylesheet and scripts.
    assert ".generated { color: var(--muted); }" in page
    assert "history.pushState(" in page
    for option in ("-v", "--version"):
        asked = subprocess.run(
            ["git", "see", option],
            cwd=tmp_path,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        assert asked.stdout == f"git-see {version()}\n"


def test_checkout_reports_its_version(tmp_path: Path) -> None:
    asked = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "git-see"), "--version"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    assert asked.stdout == f"git-see {version()}\n"


def test_uv_tool_install_reports_a_newer_release(dist: Path, repo: Repo, tmp_path: Path) -> None:
    repo.commit("first")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["UV_TOOL_DIR"] = str(tmp_path / "tools")
    env["UV_TOOL_BIN_DIR"] = str(tmp_path / "bin")
    env["XDG_CACHE_HOME"] = str(tmp_path / "cache")
    wheel = next(dist.glob("*.whl"))
    install = ["uv", "tool", "install", "--quiet", "--python", sys.executable, str(wheel)]
    subprocess.run(install, env=env, check=True)
    cache = tmp_path / "cache" / "git-see"
    cache.mkdir(parents=True)
    # Fresh, so the installed command makes no request.
    (cache / "update-check.json").write_text(
        json.dumps({"checked": time.time(), "latest": "999.0.0"})
    )
    run = subprocess.run(
        [str(tmp_path / "bin" / "git-see"), "--no-open"],
        cwd=repo.path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert run.stderr == (
        f"git see: 999.0.0 is available (you have {version()}). "
        "Upgrade with: uv tool install git-see@latest\n"
    )
