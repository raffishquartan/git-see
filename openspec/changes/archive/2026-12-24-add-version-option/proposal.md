## Why

There is no way to ask git see which version is running. The update notice names it only when a
newer release exists, so bug reports and upgrade checks rely on `uv tool list` or `pipx list`,
which say nothing about a checkout.

## What Changes

- `git see -v` and `git see --version` print `git-see <version>` and exit 0. They need no
  repository, make no network request, write no page and open no browser.
- The version is that of the code running: an installed copy reports its package version, a
  checkout reports the version in its `pyproject.toml`.
- README documents the option. Version 0.4.0 to 0.5.0 (new feature, minor).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `page-generation`: adds a version option to the command.

## Impact

`git_see/cli.py`, `git_see/update.py`, their tests, README, `pyproject.toml`, `uv.lock`.
