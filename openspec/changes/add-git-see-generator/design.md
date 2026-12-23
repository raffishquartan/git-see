# Design

## Context

Empty repository. The user's `git lolf` alias is in `~/.gitconfig`; its matching rules matter in
chunk 2, not here. macOS, system Python 3.9.6.

## Goals / Non-Goals

**Goals:** a page that stays usable with about 10,000 commits; data shaped so chunk 2 needs no
new collection; no runtime dependencies.
**Non-Goals:** server, incremental generation, non-GitHub hosts, SSH host aliases.

## Decisions

- **Python stdlib package plus a `bin/git-see` launcher** that resolves its own symlink and
  imports the package from the repo. Install is one symlink into `~/.local/bin`. A packaged
  install (pipx) is unnecessary for a single user.
- **Layout in the browser, not parsed from `git log --graph`**, because chunk 2 filters commits
  client-side and needs a new graph for each subset. Pure functions in `web/layout.js`, tested
  with `node --test`, inlined into the page at generation.
- **Lane assignment:** walk rows top-down; each lane holds the hash it is waiting for. A commit
  takes the leftmost lane waiting for it, other such lanes end there; first parent continues the
  lane; other parents reuse a waiting lane or open one. Lane 0 is reserved for the default
  branch's first-parent chain.
- **One SVG per row** covering only that row's segments, one `<path>` per colour, fixed row
  height with `content-visibility: auto` and `contain-intrinsic-size`, so rows are lazily
  painted, find-in-page still works and scroll positions stay exact.
- **Row and status-bar view models are pure functions** tested in node; `app.js` only turns
  them into DOM. A pytest recomputes the CSP hashes of a generated page and asserts there is
  no `innerHTML`, `style=` attribute or external resource.
- **Data as JSON in `<script type="application/json">`** with `<`, `>`, `&`, U+2028 and U+2029
  escaped; DOM built with `textContent` only; CSP `default-src 'none'` with hashes for the one
  inline script and style.
- **git output parsed NUL-delimited** (`-z`), decoded with `errors="replace"`. Metadata and file
  lists come from two `git log` calls so a failure to list files does not lose history. Every
  call sets `GIT_NO_LAZY_FETCH=1` and `GIT_OPTIONAL_LOCKS=0`. Rename detection is off in
  partial clones. Every log call passes `--no-show-signature --no-relative --root` and runs from
  the toplevel (or git dir when bare). Shallow boundaries are read from `git rev-parse
  --git-path shallow`. Refs come from `for-each-ref` with peeled object names; refs that do not
  peel to a commit are dropped. Remote URLs come from `git remote get-url`; a non-github SSH
  host is resolved with `ssh -G`.
- **`gh pr list --repo owner/name --json ...`** with a 45 s timeout, argument list (no shell).
  `--repo` is given as `github.com/owner/name` so `GH_HOST` cannot redirect it; owner and name
  are validated against `[A-Za-z0-9_.-]+` first. Fork parent comes from `gh repo view --json
  parent`. Time the call on a large real repository during integration.
- **Cache names** `<repo>-<8 hex of toplevel path>-<yyyy.MM.dd-HHmmss>-<ffffff>.html`; pruning
  matches that pattern and uses mtime. Written via temp file and atomic rename, mode 0600, in a
  0700 directory.
- **Light theme** following the terminal screenshot (solarized light).

- **No pydantic.** The only untrusted structured input is `gh` JSON; a small typed parser
  validates it, keeping the tool free of runtime dependencies.

## Risks / Trade-offs

- [Large repo makes a large page] → compact arrays, 500-file cap; measure on a ~6,000 commit
  repository and record the size and load time.
- [Tracking refs are stale without a fetch, or a deleted remote branch hides pushed commits] →
  documented: "on the remote" means as of the last fetch.
- [Bookmarks expire after 30 days] → requested behaviour; documented.
- [Offline, in a fork with no `upstream` remote, message numbers point at the fork] → the
  offline warning is shown.
- [`(#N)` suffix may be an issue number] → only used as a badge candidate; `gh` data wins.
