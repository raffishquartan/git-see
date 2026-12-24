## Context

`version` is static in `pyproject.toml`. `update.installation()` already recognises whether the
package metadata belongs to the running code. `bin/git-see` runs a checkout with no metadata, or
with the metadata of a different installed copy. Python 3.9 has no `tomllib`.

## Decisions

- Read package metadata only when it describes the running files (the samefile test alone:
  `installation()` also returns None for pip, uvx and `pipx run` copies, which do have a version).
  Otherwise, or when the metadata holds no version, read the `version` line of the `pyproject.toml`
  beside the package, only if that file names `git-see`. This covers checkouts and editable
  installs without reporting another copy's or another project's version.
- Rejected: `__version__` in the package with a dynamic project version. It would change the
  release workflow's `uv version --short` check and local version tagging.
- A plain flag checked after parsing, not argparse's `version` action: the action needs the string
  on every run and would exit 0 despite an unknown option.
