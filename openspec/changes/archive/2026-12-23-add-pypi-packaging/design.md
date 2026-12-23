# Design

## Context

Stdlib-only package `git_see/` with web assets in `git_see/web/`, read with `Path(__file__)`.
`bin/git-see` is a source-checkout launcher. No GitHub repository existed before this change.
`git-see` returned 404 from the PyPI JSON API on 2026-12-23.

## Decisions

- **hatchling** builds it (PEP 639 `license = "MIT"`, `license-files`). Sdist include patterns are anchored
  (`/git_see`), because unanchored ones match at any depth and leak development files.
- `bin/git-see` stays for working from a checkout; the installed command is the console script.
- **Trusted publishing**, no token. Workflow `release.yml`, triggered by `release: published`, so
  releasing is one deliberate act. `verify` job (checks, tag/version match, build, artifact) then
  `publish` job (only `id-token: write`; downloads the artifact; runs no project code).
- Actions pinned by commit SHA (updated by hand when a new release is wanted). uv is installed by
  `setup-uv`, which also fixes the Python version per matrix entry.
- `attestations: false` while the repository is private: they are signed into a public,
  append-only log with the repository owner and name. Turn on if the repository becomes public.
- No GitHub environment: a free plan cannot configure one for a private repository, so publishing
  the release is the only gate. Add one, with the matching PyPI setting, if it becomes public.
- `uv run --locked` so a stale lock fails. Tag passed to the shell through `env:`. No
  `skip-existing`, no dependency cache in the release workflow.
- `publish` runs on `ubuntu-latest` because `pypa/gh-action-pypi-publish` needs Docker; other jobs
  use `ubuntu-slim`.
- Repository starts private; the owner can make it public. No repository URL or username in
  package metadata.

## Risks

- A released version cannot be replaced on PyPI: the tag check and the checks run first.
- The PyPI name is not reserved until the first upload.
- The owner must register the pending publisher on pypi.org before the first release. It does not
  reserve the name.
- Trusted publishing from a private repository is not explicitly confirmed by any document read.
- After a partial upload a re-run fails; recover with a new patch version.
