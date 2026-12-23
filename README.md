# git see

`git lola` as a web page: `git see` writes a static HTML page of the repository's history and
opens it in the browser.

## Install

Needs Python 3.9+ and git. `gh`, signed in, is optional and adds pull request data.

```sh
ln -s "$PWD/bin/git-see" ~/.local/bin/git-see   # run from this repository
```

Check: `git see -h` prints the usage. (`git see --help` does not work: git looks for a man page.)

## Use

| Command | Effect |
|---|---|
| `git see` | generate the page and open it |
| `git see --no-open` | generate and print the path only |
| `git see --offline` | do not call `gh` |

Pages are written to `~/.cache/git-see` (or `$XDG_CACHE_HOME/git-see`), readable only by you, so
they can be bookmarked. Each run deletes pages older than 30 days; a bookmark to one stops working.

A page holds commit messages, author names and email addresses, and file paths. It holds no file
contents and makes no network requests. `git see` never fetches: "on the remote" means as of your
last `git fetch`. The only network call is `gh`, for the pull request list.

## Errors and warnings

| Message | Fix |
|---|---|
| `git: 'see' is not a git command` | `~/.local/bin` is not on `PATH`, or the link is missing |
| `not a git repository` | run inside a repository |
| `this repository has no commits` | make a commit first |
| `gh not used: ...` | install `gh`, run `gh auth login`, or check the network |
| `No GitHub remote` | no remote URL points at github.com (`git remote -v`) |
| `File lists unavailable in this clone` | a partial clone lacks the objects; `git fetch --refetch` |
| `cannot write the page` | check permissions on the cache directory |
| `could not open a browser` | open the printed path |

## Development

`scripts/check.sh` runs ruff, mypy, pytest and `node --test` (needs `uv` and `node`).
`uv run python scripts/fixture_page.py out.html` writes a 10,000-commit page for load testing.
