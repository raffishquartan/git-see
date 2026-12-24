# Proposal

## Why

`uv tool` and `pipx` installs never upgrade themselves, so users stay on old releases without
knowing that a newer one exists.

## What Changes

- An installed `git see` asks PyPI, at most once a day, for the latest released version.
- When that is newer than the running one, it prints one line on stderr with the upgrade command.
  Nothing is upgraded, asked, or shown in the page.
- `--offline` and `git config see.updateCheck false` turn the check off.
- A checkout run does not check.
- README documents the second network call and what it sends.
- Version 0.4.0.

## Capabilities

### New Capabilities
- `update-notice`: telling an installed user that a newer release exists.

### Modified Capabilities

## Impact

New module `git_see/update.py`, a few lines in `git_see/cli.py`, README, `pyproject.toml`,
`uv.lock`, tests. No new dependency. New outbound request to `pypi.org`.
