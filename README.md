# git see

`git lola` as a web page: `git see` writes a static HTML page of the repository's history and
opens it in the browser.

## Install

Needs macOS or Linux, Python 3.9+ and git. `gh`, signed in, is optional and adds pull request data.

```sh
uv tool install git-see     # or: pipx install git-see
```

Check: `git see -h` prints the usage. (`git see --help` does not work: git looks for a man page.)

Upgrade with `uv tool upgrade git-see` (or `pipx upgrade git-see`).

If `~/.local/bin/git-see` is a link to a checkout of this project, remove it before installing.

## Use

| Command | Effect |
|---|---|
| `git see` | all history (`git lola`) |
| `git see 'feat/*' '*rbac*'` | narrowed like `git lolf`; `origin/` branches are included |
| `git see main '^v1.0'` | `^` excludes |
| `git see --lol` | start on the current branch only |
| `git see --no-open` | generate and print the path only |
| `git see --offline` | do not call `gh` |

Quote globs: zsh and bash expand a bare `*` themselves.

Filters take branch globs, tags, `HEAD`, `@`, hash prefixes and `~N` / `^N`. Ranges (`a..b`),
`@{...}`, `^{...}`, `:/text` and `[[:alpha:]]` classes are not supported.

### In the page

| Do | Result |
|---|---|
| type in the filter box, Enter | apply that filter |
| `filter: on/off` | turn the filter off and on |
| `current branch (lol)` | only what `HEAD` reaches |
| `jump to ...` a branch or tag | select it and bring it into view (switching to all history if it is hidden) |
| click a graph line or dot | thicken that line of history; click again to undo |
| `thread:` button | thicken the branch down to its fork, or all ancestors |
| click a commit row | side panel; Esc closes it |
| copy buttons in the panel | copy the short hash, a parent hash, the author name or email |
| `#12` badge | open the pull request |

The selected commit is scrolled to when a filter, jump or reload leaves it off screen.
Every change is in the URL, so Back, Forward and bookmarks work. A commit that is not on the
remote has no GitHub links. Tags are linked only when `gh` confirms they are pushed.

Pages are written to `~/.cache/git-see` (or `$XDG_CACHE_HOME/git-see`), readable only by you, so
they can be bookmarked. Each run deletes pages older than 30 days; a bookmark to one stops working.

A page holds commit messages, author names and email addresses, and file paths. It holds no file
contents and makes no network requests. `git see` never fetches: "on the remote" means as of your
last `git fetch`. The only network calls are `gh`, for pull requests and pushed tags.

## Errors and warnings

| Message | Fix |
|---|---|
| `git: 'see' is not a git command` | install it, and check `~/.local/bin` is on `PATH` |
| `Executable already exists: git-see` | remove the old `~/.local/bin/git-see` link, then install again |
| `not a git repository` | run inside a repository |
| `this repository has no commits` | make a commit first |
| `no branch/ref matches: X` | check the name (`git branch -a`, `git tag`) |
| `revision syntax not supported: X` | use a branch, tag or hash |
| `zsh: no matches found` | quote the glob |
| `HEAD has no commit` | drop `--lol`, or commit on the branch |
| `gh not used: ...` | install `gh`, run `gh auth login`, or check the network |
| `No GitHub remote` | no remote URL points at github.com (`git remote -v`) |
| `File lists unavailable in this clone` | a partial clone lacks the objects; `git fetch --refetch` |
| `cannot write the page` | check permissions on the cache directory |
| `could not open a browser` | open the printed path |
