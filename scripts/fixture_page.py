"""Write a synthetic large page (10,000 commits, 200 branches) to measure the viewer.

Usage: uv run python scripts/fixture_page.py OUTPUT.html
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from git_see.model import Commit, History, Ref, RefKind  # noqa: E402
from git_see.page import build_data, render  # noqa: E402
from git_see.prs import PrResult, PrStatus  # noqa: E402
from git_see.remote import Remote, Remotes  # noqa: E402

COMMITS = 10_000
BRANCHES = 200
HOSTILE = "</script><img src=x onerror=alert(1)>"


def build() -> History:
    random.seed(1)
    stamp = "2026-01-01T00:00:00+00:00"
    hashes = [f"{random.getrandbits(160):040x}" for _ in range(COMMITS)]
    trunk = COMMITS // 2
    parents: list[list[str]] = [[] for _ in range(COMMITS)]
    refs = [Ref("refs/heads/main", RefKind.BRANCH, hashes[0])]
    for i in range(trunk - 1):
        parents[i] = [hashes[i + 1]]
    per_branch = (COMMITS - trunk) // BRANCHES
    for branch in range(BRANCHES):
        start = trunk + branch * per_branch
        fork = random.randrange(trunk)
        for i in range(start, start + per_branch - 1):
            parents[i] = [hashes[i + 1]]
        parents[start + per_branch - 1] = [hashes[fork]]
        refs.append(Ref(f"refs/heads/feat/branch-{branch}", RefKind.BRANCH, hashes[start]))
    # Branch commits come first so every child precedes its parent.
    order = [*range(trunk, COMMITS), *range(trunk)]
    commits = [
        Commit(
            hashes[i],
            parents[i],
            "A",
            "a@example.com",
            stamp,
            "A",
            "a@example.com",
            stamp,
            HOSTILE if n == 0 else f"feat: change {i} with a plausible subject line",
            HOSTILE if n == 0 else f"feat: change {i} with a plausible subject line",
            [("M", f"src/module_{i % 50}/file_{i % 7}.py"), ("A", f"tests/test_{i % 90}.py")],
            2,
        )
        for n, i in enumerate(order)
    ]
    return History("fixture", Path("/x/fixture"), commits, refs, hashes[0], "refs/heads/main")


def main() -> None:
    history = build()
    data = build_data(
        history,
        Remotes(Remote("origin", "acme/fixture"), None),
        PrResult(PrStatus.SKIPPED, "synthetic fixture"),
        pr_slug="acme/fixture",
        pushed={c.hash: "origin" for c in history.commits},
        tags={},
        initial_filter="",
        initial_lol=False,
        trunk=("refs/heads/main", history.head_commit or ""),
        generated_at="2026-01-02T03:04:05+00:00",
    )
    Path(sys.argv[1]).write_text(render(data))


if __name__ == "__main__":
    main()
