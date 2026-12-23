# Proposal

## Why

Releasing takes a `gh release create` command; the owner wants pushing a `vX.Y.Z` tag to release.
The repository is now public, so the reason for turning attestations off has gone.

## What Changes

- **BREAKING (process):** the release workflow runs on a pushed `v*` tag, no longer on a published
  GitHub release. After a successful upload it creates the GitHub release if there is none.
- PyPI attestations are published.
- Only plain `vX.Y.Z` tags upload. Creating a release by hand is no longer the documented way.

## Capabilities

### New Capabilities

### Modified Capabilities
- `distribution`: what starts a release, what it creates, attestations.

## Impact

`.github/workflows/release.yml`, `DEVELOPING.md`. No package or version change. The PyPI publisher
registration (workflow file name, no environment) is unchanged.
