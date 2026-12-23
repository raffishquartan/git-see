## MODIFIED Requirements

### Requirement: Releases are published by the release workflow
Pushing a `v*` tag SHALL upload the package to PyPI through trusted publishing, with no stored PyPI
token. The upload SHALL happen only after all checks pass on every supported Python version, and
only if the tag is `v` followed by the package version, is a plain `vX.Y.Z` and is on `main`. After a
successful upload a GitHub release for the tag SHALL exist.

#### Scenario: Tag does not match the version
- **WHEN** `v9.9.9` is pushed while the version is different
- **THEN** the workflow fails, nothing is uploaded and the workflow creates no release

#### Scenario: Pre-release version
- **WHEN** `v1.0.0rc1` is pushed with that package version
- **THEN** nothing is uploaded

#### Scenario: Release from an unmerged commit
- **WHEN** the tagged commit is not on `main`
- **THEN** nothing is uploaded

#### Scenario: A check fails
- **WHEN** lint, type check or a test fails for the tagged commit
- **THEN** nothing is uploaded

#### Scenario: Release already exists
- **WHEN** the tag was created by creating a GitHub release
- **THEN** the package is uploaded and that release is left as it is

### Requirement: The upload job is restricted
Only the upload job SHALL be able to request the publishing identity, and only the job creating the
GitHub release SHALL be able to write to the repository. Uploads SHALL carry attestations. A
manually started run SHALL check and build without uploading.

#### Scenario: Manual run
- **WHEN** the release workflow is started by hand, on a branch or a tag
- **THEN** it checks and builds, and uploads nothing to PyPI
