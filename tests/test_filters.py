from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from git_see.filters import FilterError, select
from git_see.gitdata import collect
from git_see.model import History
from tests.conftest import Repo

FIXTURES = Path(__file__).parent / "fixtures"
TABLE = json.loads((FIXTURES / "filter_cases.json").read_text())


@pytest.fixture
def built(repo: Repo) -> tuple[Repo, History, dict[str, str]]:
    tree = repo.git("mktree")
    hashes: dict[str, str] = {}
    for name, parents in TABLE["commits"]:
        args = [arg for parent in parents for arg in ("-p", hashes[parent])]
        hashes[name] = repo.git("commit-tree", tree, *args, "-m", name)
    for ref, target in TABLE["refs"].items():
        repo.git("update-ref", ref, hashes[target])
    repo.git("symbolic-ref", "refs/remotes/origin/HEAD", TABLE["originHead"])
    repo.git("symbolic-ref", "HEAD", TABLE["head"])
    return repo, collect(repo.path), hashes


def expand(args: list[str], hashes: dict[str, str]) -> list[str]:
    return [re.sub(r"\{(c\d+)\}", lambda m: hashes[m.group(1)][:7], arg) for arg in args]


@pytest.mark.parametrize("case", TABLE["cases"], ids=lambda case: " ".join(case["args"]))
def test_matches_table_and_lolf(
    case: dict[str, list[str]], built: tuple[Repo, History, dict[str, str]]
) -> None:
    repo, history, hashes = built
    args = expand(case["args"], hashes)
    lolf = subprocess.run(
        ["sh", str(FIXTURES / "lolf.sh"), *args], cwd=repo.path, capture_output=True, text=True
    )
    if "error" in case:
        assert lolf.returncode != 0
        with pytest.raises(FilterError, match=re.escape(str(case["error"]))):
            select(history, args)
        return
    assert lolf.returncode == 0, lolf.stderr
    names = {h: name for name, h in hashes.items()}
    assert sorted(names[h] for h in select(history, args)) == case["shows"]
    assert sorted(re.findall(r"[0-9a-f]{7}.* (c\d+)$", lolf.stdout, re.M)) == case["shows"]


@pytest.mark.parametrize("arg", TABLE["unsupported"])
def test_unsupported_syntax(arg: str, built: tuple[Repo, History, dict[str, str]]) -> None:
    with pytest.raises(FilterError, match="not supported"):
        select(built[1], [arg])
