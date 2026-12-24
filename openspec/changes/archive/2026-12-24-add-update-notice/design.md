# Design

## Context

`git see` is a short-lived, stdlib-only CLI supporting Python 3.9+. Its cache directory holds
pages and prunes only names matching the page pattern.

## Goals / Non-Goals

**Goals:** see proposal.md. **Non-Goals:** prompting, self-upgrade, a notice in the page,
pre-release versions, other package indexes.

## Decisions

- **Installed means: the running file is the one the `git-see` distribution records.**
  `importlib.metadata` locates `git_see/update.py`; if that is not this file, it is a checkout or
  editable install. Checking only that metadata exists would nag a `bin/git-see` run beside an
  installed copy. Looking for `.git` or `pyproject.toml` depends on layout.
- **Which installs are checked**, from the marker file in `sys.prefix`: `uv-receipt.toml` (uv tool)
  gives `uv tool install git-see@latest`, which also upgrades pinned and wheel-file installs, so
  the receipt need not be parsed. `pipx_metadata.json` in a directory under `venvs` (pipx install;
  `pipx run` environments live in a cache) gives `pipx upgrade <directory name>`, which carries any
  `--suffix` (`--global` under `/opt/pipx`). Both only when git-see is the environment's main package
  (the uv directory name; `main_package` in pipx's metadata), not when it was added to another's. Anything else (`uvx`, `pipx run`, pip, venv) has no reliable command: no check.
  The metadata comparison uses `samefile`; a missing record means not installed.
- **Daemon thread with one deadline.** A `urllib` timeout applies per socket operation and not to
  name resolution, so it cannot bound the delay. The thread starts after the repository and
  filters are validated, and the main thread waits for it, after opening the browser, only until
  one second from the start. The thread catches every `Exception`: a traceback there would break
  "silent on any error".
- **Record the attempt before requesting**, in the main thread, creating the cache directory
  (mode 0700) if needed. A request cut off at exit would otherwise be retried on every run. If the
  record cannot be written, no request is made. Cost: on a network that never answers within a
  second, the version is never learned.
- **Cache:** `update-check.json` in the page cache directory (`checked`, `latest`), replaced
  atomically from a temporary file of its own name, so simultaneous runs do not collide.
  Runs started at the same moment
  may each ask once; a lock is not worth it. A corrupt file or a time in the future counts as stale. A failed request keeps the known version.
- **Off switch: `git config see.updateCheck false`.** It is a git command, and the setting
  persists without editing shell startup files. All values are read (`--get-all`) and any false
  one wins, so a repository's config cannot undo a global `false`. `git config` is run directly:
  exit 1 (unset) means on; any other failure, such as a non-boolean, means off.
- **Notice:** skipped when `sys.stderr` is `None`; write errors are ignored.
- **Versions** must `fullmatch` `X.Y.Z` in bounded ASCII digits, both from PyPI and from the cache. This also stops text from the network reaching
  the terminal. The response read is capped at 2 MiB.

## Risks / Trade-offs

- [PyPI lags a release by minutes] -> the next day's check sees it.
- [Python without CA certificates] -> silent, no notice; documented.
- [A pinned pipx install reports nothing to upgrade] -> README says how to reinstall.
