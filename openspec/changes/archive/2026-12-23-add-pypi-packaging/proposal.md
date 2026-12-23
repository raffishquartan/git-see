# Proposal

## Why

`git see` can only be installed by cloning the repository and linking `bin/git-see` onto `PATH`.
The user wants to install it from PyPI.

## What Changes

- The project builds as a wheel and sdist named `git-see`, with a `git-see` console script, so
  `uv tool install git-see` or `pipx install git-see` provides `git see`.
- The published files are the program, README and licence only.
- MIT licence, copyright "git-see contributors", with no personal name or email address.
- A GitHub Actions workflow runs the checks, and a second one publishes a release to PyPI using
  trusted publishing (no stored token).
  The published package makes the program source public even while the repository is private.
- README: install and upgrade from PyPI, moving from the symlink install, how a release is made.
- Version 0.2.0, the first one published. macOS and Linux only, Python 3.9 to 3.14.

## Capabilities

### New Capabilities
- `distribution`: how `git see` is packaged, installed and released.

### Modified Capabilities

## Impact

`pyproject.toml`, `uv.lock`, `LICENSE`, `README.md`, `.github/workflows/`, a packaging test.
No change to the program's behaviour. Build-time dependency on hatchling only.
