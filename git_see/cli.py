"""The `git see` command."""

from __future__ import annotations

import argparse
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path

from git_see import update
from git_see.cache import cache_dir, prune, write_page
from git_see.filters import FilterError, select
from git_see.gitdata import GitError, collect
from git_see.page import build_data, render
from git_see.prs import GhError, PrResult, PrStatus, fetch, pr_repository, pushed_tags
from git_see.remote import Remotes, default_branch, find_remotes, reachable


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="git see",
        description="Show this repository's history (git lola) as a web page.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "filters", nargs="*", metavar="filter", help="branches or revisions, as for git lolf"
    )
    parser.add_argument("--lol", action="store_true", help="start on the current branch only")
    parser.add_argument("--offline", action="store_true", help="make no network calls")
    parser.add_argument("--no-open", action="store_true", help="write the page, do not open it")
    parser.add_argument("-v", "--version", action="store_true", help="print the version and exit")
    return parser.parse_intermixed_args(argv)


def _pull_requests(remotes: Remotes, offline: bool) -> tuple[PrResult, str | None]:
    if remotes.chosen is None:
        return PrResult(PrStatus.NO_REMOTE, remotes.reason), None
    upstream = remotes.upstream.slug if remotes.upstream else None
    if offline:
        slug = pr_repository(remotes.chosen.slug, upstream, ask_gh=False)
        return PrResult(PrStatus.SKIPPED, "--offline was given"), slug
    try:
        slug = pr_repository(remotes.chosen.slug, upstream, ask_gh=True)
    except GhError as error:
        return PrResult(PrStatus.UNAVAILABLE, str(error)), remotes.chosen.slug
    return fetch(slug), slug


def _gh_answered(prs: PrResult) -> bool:
    return prs.status in (PrStatus.OK, PrStatus.TRUNCATED)


def _generate(filters: list[str], lol: bool, offline: bool) -> tuple[Path, update.Check | None]:
    history = collect(Path.cwd())
    if filters:
        select(history, filters)  # fail before doing any network work
    if lol and not history.head_commit:
        raise FilterError("HEAD has no commit, so there is no current branch to show")
    check = update.start(history.path, offline)  # runs while the page is made
    remotes = find_remotes(history.path)
    prs, pr_slug = _pull_requests(remotes, offline)
    if prs.status is PrStatus.UNAVAILABLE:
        print(f"git see: gh not used: {prs.reason}", file=sys.stderr)
    name = remotes.chosen.name if remotes.chosen else None
    names = [r.name for r in (remotes.chosen, remotes.upstream) if r]
    data = build_data(
        history,
        remotes,
        prs,
        pr_slug=pr_slug,
        pushed=reachable(history.path, names),
        tags=pushed_tags(remotes.chosen.slug) if remotes.chosen and _gh_answered(prs) else {},
        initial_filter=" ".join(filters),
        initial_lol=lol,
        trunk=default_branch(history.path, history, name),
        generated_at=datetime.now().astimezone().isoformat(timespec="seconds"),
    )
    directory = cache_dir()
    page = write_page(directory, history.name, str(history.path), render(data))
    try:
        prune(directory, time.time())
    except OSError as error:
        print(f"git see: could not prune old pages: {error}", file=sys.stderr)
    return page, check


def main(argv: list[str] | None = None) -> int:
    args = _parse(sys.argv[1:] if argv is None else argv)
    if args.version:
        print(f"git-see {update.version()}")
        return 0
    try:
        page, check = _generate(args.filters, args.lol, args.offline)
    except (GitError, FilterError) as error:
        print(f"git see: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"git see: cannot write the page: {error}", file=sys.stderr)
        return 1
    print(page)
    if not args.no_open and not webbrowser.open(page.as_uri()):
        print("git see: could not open a browser; open the path above", file=sys.stderr)
    if check:
        update.report(check)
    return 0
