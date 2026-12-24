# Tasks

## 1. Check

- [x] 1.1 Add `git_see/update.py` (installed detection, off switch, daily cache, fetch, notice)
  with `tests/test_update.py` covering each spec scenario and error path without network; verify
  `uv run pytest tests/test_update.py`
- [x] 1.2 Call it from `git_see/cli.py`; verify CLI tests for the notice, `--offline`, and a
  failing run; `--offline` help says it makes no network calls; an autouse test fixture keeps
  tests off the network

## 2. Release notes and docs

- [x] 2.1 README (including the "only network calls are `gh`" sentence and the `--offline` row): the second network call, what is sent, how to turn it off and see the setting,
  checkout runs, error table row; verify the documented git config commands run as written
- [x] 2.2 Set version 0.4.0 and run `uv lock`; add a `tests/test_package.py` test that a `uv tool`
  install prints the notice from a seeded cache, and check a `bin/git-see` run does not; then `scripts/check.sh` exits 0
