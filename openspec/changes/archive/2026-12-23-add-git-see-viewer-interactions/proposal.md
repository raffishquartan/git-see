# Proposal

## Why

The chunk 1 page is read-only. The point of `git see` is to filter like `git lolf`, follow one
line of history, and inspect commits and their pull requests.

## What Changes

- `git see [<filter>...]` with `git lolf` matching (origin/ branches included), and `--lol`.
- In the page: editable filter box, filter on/off button, current-branch (lol) button, branch and
  tag dropdown that scrolls to the ref, click-to-thicken lines with a toggle, commit side panel,
  PR badges and GitHub links.
- Every view change is recorded in the URL, so back/forward and bookmarks work.

## Capabilities

### New Capabilities

- `view-navigation`: which commits are shown, moving around them, and URL state.
- `commit-inspection`: side panel, PR badges and GitHub links.

### Modified Capabilities

- `page-generation`: the command accepts filter arguments and `--lol`.

## Impact

New browser modules for filtering, threads and URL state; matching logic in Python for command
line validation; larger status bar. No new dependencies or collected git data.
