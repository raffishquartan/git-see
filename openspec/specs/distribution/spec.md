# distribution Specification

## Purpose
How `git see` is packaged, installed and released.

## Requirements

### Requirement: Installable as a Python package
The project SHALL build a package named `git-see` that needs Python 3.9 or later, has no runtime
dependencies, and installs a `git-see` command that git runs as `git see`.

#### Scenario: Clean install
- **WHEN** the built wheel is installed into an empty environment whose scripts are on `PATH`
- **THEN** `git see --no-open --offline` in a repository writes a page containing its history and
  the page's scripts and styles

### Requirement: Published contents are limited
The wheel SHALL contain only the program and package metadata. The sdist SHALL contain only the
program, README, licence, build configuration and the ignore file the build tool always adds.

#### Scenario: No development files
- **WHEN** the package is built from a checkout that holds tests, specs and session files
- **THEN** none of them are in the wheel or the sdist

### Requirement: Licence and authorship
The package SHALL declare the MIT licence, ship the licence text, and name "git-see contributors"
as author with no personal name or email address.

#### Scenario: Metadata
- **WHEN** the wheel metadata is read
- **THEN** it declares MIT, the licence file is included and no email address appears

### Requirement: Releases are published by the release workflow
A published GitHub release SHALL upload the package to PyPI through trusted publishing, with no
stored PyPI token. The upload SHALL happen only after all checks pass on every supported Python version, and only if the release tag
is `v` followed by the package version, the released commit is on `main` and the release is not
marked pre-release.

#### Scenario: Tag does not match the version
- **WHEN** a release tagged `v9.9.9` is published while the version is different
- **THEN** the workflow fails and nothing is uploaded

#### Scenario: Release from an unmerged commit
- **WHEN** the released commit is not on `main`
- **THEN** nothing is uploaded

#### Scenario: A check fails
- **WHEN** lint, type check or a test fails for the released commit
- **THEN** nothing is uploaded

### Requirement: The upload job is restricted
Only the upload job SHALL be able to request the publishing identity, and it SHALL NOT publish
attestations, which would put the private repository's owner and name in a public log. A manually
started run SHALL check and build without uploading.

#### Scenario: Manual run
- **WHEN** the release workflow is started by hand
- **THEN** it checks and builds, and uploads nothing to PyPI

### Requirement: Checks run on GitHub
The repository SHALL run its full checks on pull requests with the newest supported Python, and on
pushes to `main` with every supported Python version.

#### Scenario: Pull request
- **WHEN** a pull request changes program code
- **THEN** lint, format, type, Python and JavaScript checks run and report a result
