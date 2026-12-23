# Design

## Decisions

- Pure parts (`panelView` fields, `jump` setting `sel`) are unit tested; DOM layout, tooltips,
  clipboard and scrolling are checked in a browser.
- Both times come from git and are equal unless a commit was amended or rebased, so the author time
  is shown only when different.
- Tooltips are CSS on a `data-tip` attribute: native `title` waits about a second.
- Copy uses `navigator.clipboard.writeText` from the click; a refusal is reported on the button.
  The copy icon is inline SVG, so the CSP needs no change.
- A copy button copies exactly the text shown (short hash, name, email).
- "Visible" means the whole row lies between the header's measured bottom and the window's bottom.
- Reveal happens in the navigate and load paths, never in render, so Back, Forward and thread
  changes cannot trigger it. It runs when the selection or the set of rows changes.
- Short hashes are 8 characters everywhere. The heading's copy button copies it without the `#`.
- Tooltips open below their target, left aligned, so the panel does not clip them.
- The header is one flex row; the filter box starts narrow and takes the spare width.
- "not a PR" is shown even when `gh` data is incomplete; the header already warns of that.
- A row both jumped to and selected keeps an edge marker so the jump mark stays visible.
- Back and Forward keep restoring the stored scroll position and do not move to the selection. A
  first load or reload restores it and then brings the selection into view if off screen.
- Commit messages are shown verbatim, including any angle-bracketed addresses in trailers.
