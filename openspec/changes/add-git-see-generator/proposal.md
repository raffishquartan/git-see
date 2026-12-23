# Proposal

## Why

`git lol` / `git lola` output in a terminal makes it hard to follow one branch line over many
commits or to relate commits to GitHub. A `git see` command shows the same history as a web page.

This is chunk 1 of 2: the generator and a read-only graph page. Chunk 2
(`add-git-see-viewer-interactions`) adds filter arguments, lol/lola switching, URL state, the
ref dropdown, thread highlighting, the commit side panel, PR badges and GitHub links.

## What Changes

- New `git see` command (an executable `git-see` on PATH; no gitconfig alias).
- Collects all history shown by `git log --all`, plus which commits are on the GitHub remote and
  which GitHub pull requests exist (via `gh`, falling back cleanly when offline).
- Writes one self-contained static HTML page per run into a user cache, prunes pages older than
  30 days, and opens the new page in the browser.
- The page draws the lola graph with short hash, ref names and subject, and a status bar with the
  repository, generation time and a visible warning when `gh` data is missing.

## Capabilities

### New Capabilities

- `page-generation`: running the command, the data it collects, the cache and browser opening.
- `commit-graph`: what the generated page shows.

### Modified Capabilities

None (empty repository).

## Impact

New repository. Runtime: Python 3.9+ standard library only, `git`, optionally `gh`. Development:
`uv` (pytest, ruff, mypy) and `node` (built-in test runner). Out of scope: a remote for this
repository, live refresh, a server process, fetching.
