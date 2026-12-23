# Developing git see

`scripts/check.sh` runs ruff, mypy, pytest and `node --test`. It needs `uv`, `node` and network
access (the packaging test builds the package).
`uv run python scripts/fixture_page.py out.html` writes a 10,000-commit page for load testing.

To run a checkout as `git see`: `ln -s "$PWD/bin/git-see" ~/.local/bin/git-see`.

## Releasing

Once, on pypi.org under "Publishing", add a pending publisher: PyPI project name `git-see`, the
GitHub owner and repository of this project, workflow name `release.yml`, environment left blank.
It does not reserve the name; only the first upload does, so publish the first release soon after.

For each release:

1. Set `version` in `pyproject.toml`, run `uv lock`, and merge to `main`.
2. Optionally rehearse: run the `release` workflow by hand. It checks and builds, and uploads nothing.
3. Tag the merged commit and push the tag:

   ```sh
   git switch main && git pull
   git tag v<version> && git push origin v<version>
   ```

The workflow uploads to PyPI, with attestations, then creates the GitHub release with generated
notes. Release by pushing the tag, not with `gh release create`: that publishes the release page
before any check has run. Only plain `X.Y.Z` versions are uploaded.

If only the release-page step fails, the package is already published: re-run the failed job.

The workflow refuses to upload if a check fails on any supported Python, the tag does not match the
version or the commit is not on `main`. These guards are in `release.yml` itself: anyone who can
push to the repository can change them.

If an upload fails and PyPI holds no file of that version (for example the publisher was not
registered), re-run the failed job. A published file cannot be replaced, so after a partial upload
release a new version.

## Pins

Update by hand: workflow actions (by commit), the uv version in both workflows, and the build tools:

```sh
echo hatchling | uv pip compile - --generate-hashes --python-version 3.14 -o build-constraints.txt
```

Consider protecting `v*` tags and adding an environment (named on PyPI too).
