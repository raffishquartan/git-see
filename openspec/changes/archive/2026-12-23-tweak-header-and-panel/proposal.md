# Proposal

## Why

Using the page showed that the header takes two rows, the side panel wastes space and repeats a
time, hashes and addresses cannot be copied, and a selected commit can end up off screen.

## What Changes

- Header: one row holding repository name, filter box (grows into spare width), buttons, a narrow
  "jump to ..." box, then the generation time. Warnings and filter errors may wrap below.
- Panel heading: `#` and the short hash (as shown in graph rows), with the full hash on hover and a
  copy button. No separate "commit" field.
- "pull request" and its number on one line, or "pull request: not a PR".
- Author, and committer when a different person, as name and email without angle brackets.
- "committed <time>" on one line. "authored <time>" only when it differs from the commit time.
- Copy buttons beside the short hash, each parent, the author name and the author email.
- Hovering a parent quickly says that clicking goes to it.
- Choosing in "jump to ..." selects that commit and opens its panel.
- The selected commit is scrolled into view when a change leaves it off screen. It is not moved
  when already visible, and clicking a graph line or changing thread mode never scrolls.
- Version 0.3.0.

## Capabilities

### New Capabilities

### Modified Capabilities
- `commit-inspection`: side panel content and copying.
- `view-navigation`: header layout, jump selects, keeping the selection in view.

## Impact

`git_see/web/` (app.js, view.js, state.js, style.css, template.html), JS tests, `pyproject.toml`.
No change to data collection, the CSP or the URL format.
