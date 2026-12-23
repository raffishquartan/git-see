# Tasks

## 1. Scaffold

- [ ] 1.1 `pyproject.toml` (pytest, ruff, mypy strict), package, `bin/git-see`, `scripts/check.sh` running ruff, ruff format check, mypy, pytest and `node --test`; verify it exits 0

## 2. Collection

- [ ] 2.1 git collection: commits, refs, HEAD, files, 500 cap, non-UTF-8; verify with pytest on real temporary repos, red then green, including not-a-repo, empty-repo, unborn HEAD, bare, shallow clone, hostile git config, subdirectory and the files-unavailable path
- [ ] 2.2 GitHub remote selection, URL parsing with credential stripping, insteadOf and SSH alias resolution, no-remote reason, on-remote marking, default-branch choice; verify with pytest
- [ ] 2.3 PR data: `gh` call and every failure mode, truncation, recorded fields, fork parent and upstream choice, merge-commit-then-message matching; verify with pytest using a fake `gh` on PATH

## 3. Page

- [ ] 3.1 Cache: naming, atomic 0600 write, pruning, unwritable directory; verify with pytest
- [ ] 3.2 `web/layout.js` lane layout with trunk in lane 0; verify with `node --test` (linear, merge, fork, octopus, several roots, missing parent)
- [ ] 3.3 Template, styles, row and status bar rendering, safe JSON embedding and CSP, view models tested in node; verify CSP hashes and escaping with pytest and the rendered page in a real browser, including the hostile subject
- [ ] 3.4 CLI (`--no-open`, `--offline`, `-h`, errors, browser failure); verify with pytest

## 4. Documentation and integration

- [ ] 4.1 README: install with a check per step, usage, cache location, what is and is not collected, error-to-fix table; verify each command in it
- [ ] 4.2 Run `scripts/check.sh` and generate pages for two real repositories and the 10,000-commit fixture; record size, load time and `gh` time against the spec limits
