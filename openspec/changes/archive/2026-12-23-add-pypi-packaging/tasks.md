## 1. Package

- [x] 1.1 Failing test `tests/test_package.py`: build, check wheel/sdist file lists and metadata,
      install into a fresh venv, run `git see --no-open --offline` in a temp repository
- [x] 1.2 `pyproject.toml` build system, metadata, console script, sdist include; `LICENSE`

## 2. Automation

- [x] 2.1 `.github/workflows/ci.yml`
- [x] 2.2 `.github/workflows/release.yml`; check the tag/version step locally for match and mismatch

## 3. Docs and version

- [x] 3.1 README: install, upgrade, symlink replacement, release steps, error rows
- [x] 3.2 Version 0.2.0 and `uv.lock`
- [x] 3.3 `scripts/check.sh` passes with `--locked`; also pytest on Python 3.9 and 3.14

## After the change (not implementation tasks)

GitHub repository, pull request and a manual run of the release workflow follow the delivery
steps. Owner steps (PyPI pending publisher, publishing release `v0.2.0`) are in the README.
