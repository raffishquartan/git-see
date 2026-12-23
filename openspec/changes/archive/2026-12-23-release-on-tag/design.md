# Design

## Decisions

- One trigger, `push: tags: ["v*"]`. Keeping `release:` too would run twice for
  `gh release create`, which creates a tag.
- Publishing and release creation are in one run: a release made with the workflow's token starts
  no other workflow.
- The workflow creates the release after the upload, so that release never names an unpublished
  version. One created by hand with `gh release create` exists before any check, so it is not the
  documented way.
  Its job alone has `contents: write`, has no checkout, and uses `gh release create --verify-tag
  --generate-notes`, skipping if the release exists.
- Publishing is conditional on a tag push; a manual run, even on a tag, only checks and builds.
- Attestations are the publish action's default; only the upload job has `id-token: write`.
- Only `vX.Y.Z` tags pass, so a pre-release version cannot be uploaded by mistake.

## Risks

- Anyone who can push can push a tag; the guards live in the workflow file, as before.
- A tag on a commit older than this change runs that commit's workflow, which ignores tag pushes.
