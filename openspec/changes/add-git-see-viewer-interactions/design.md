# Design

## Context

Chunk 1 collects everything needed and lays out any commit subset in the browser.

## Goals / Non-Goals

**Goals:** view changes under one second on 10,000 commits.
**Non-Goals:** regenerating data from the page, `git rev-parse` syntax beyond the listed forms,
linking tags (a local tag may not exist on the remote and no network lookup is made).

## Decisions

- **State lives in `location.hash`** as `URLSearchParams` keys `f` (filter), `off`, `lol`, `ref`,
  `sel`, `t` (thread: `child` or `child..parent`), `all` (ancestors mode). A missing key takes the
  default embedded by the command, so an explicitly empty filter is `f=`. Changes use
  `history.pushState` with a hash (works on `file:`), one `popstate` handler and manual scroll
  restoration. Scroll position is saved to `history.state` by `replaceState` debounced 200 ms and
  just before each push: Chrome silently drops rapid `replaceState` calls.
- **Matching is implemented twice** (`git_see/filters.py` for the command line, `web/filter.js`
  for the page) because neither runtime can call the other. One JSON case table,
  `tests/fixtures/filter_cases.json`, is run by both test suites. Both work from the collected
  refs, not `git rev-parse`, and follow git's ref precedence; symbolic refs under
  `refs/remotes/` are collected as aliases. A differential pytest runs the real `lolf` script
  (vendored as `tests/fixtures/lolf.sh`) for every supported table row and compares commit sets.
- **Threads** come from first-parent ownership, claimed in this order until a claimed commit (the
  fork): the trunk; each merge's second parent, oldest merge first; ref tips, ancestors before
  descendants; then remaining commits in row order. A merge edge into an already-claimed commit
  highlights that edge plus the owner from there down. The layout
  records which child-to-parent edges each segment carries; highlighting adds a thick overlay path
  and never re-lays out.
- **Pull request membership** is computed from the graph on selection, independently of threads.
- **Re-render only when the set of commits changes**; selection, badges and highlight update
  classes and overlays.
- **Pushed tags** come from `git ls-remote --tags` (not a fetch; no prompts, 20 s limit,
  skipped with `--offline`).
- **Links are built in one pure module** from the GitHub base URL, with each path segment
  percent-encoded; anything not starting `https://github.com/` is not linked. All use
  `target=_blank rel="noopener noreferrer"`.

## Risks / Trade-offs

- [Matchers drift] → shared case table.
- [Squash and rebase merges have no branch relation in the graph] → only the merged commit is badged.
- [Back with a large repository re-renders] → measured against the 10,000 commit fixture.
