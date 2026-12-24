# update-notice Specification

## Purpose
Tells someone running an installed `git see` that a newer release exists, without upgrading it.

## Requirements

### Requirement: Notice of a newer release
When the latest released version is newer than the running one, a successful `git see` SHALL
print one line on stderr naming both versions and the command that upgrades this installation. It
SHALL NOT prompt for input, upgrade anything, or add anything to the page.

#### Scenario: Newer release
- **WHEN** 0.4.0 runs and the latest release is 0.5.0
- **THEN** one stderr line names 0.5.0, 0.4.0 and the upgrade command, stdout is only the page
  path and the exit status is zero

#### Scenario: Up to date or ahead
- **WHEN** the latest release is the same as or older than the running version
- **THEN** nothing is printed about versions

#### Scenario: uv installation
- **WHEN** the running copy was installed with `uv tool install`, pinned or not
- **THEN** the command shown is `uv tool install git-see@latest`

#### Scenario: pipx installation
- **WHEN** the running copy was installed with `pipx install`
- **THEN** the command shown is `pipx upgrade` with the name pipx gave that installation

#### Scenario: Standard error closed
- **WHEN** standard error is closed or cannot be written
- **THEN** no notice is written anywhere and the exit status is unchanged

### Requirement: Checked at most once a day
The command SHALL request the latest version at most once in 24 hours, whether or not the request
succeeds, and SHALL reuse the cached answer in between.

Runs started at the same moment MAY each make the request.

#### Scenario: Second run the same day
- **WHEN** `git see` runs again within 24 hours
- **THEN** no request is made and a cached newer version is still reported

#### Scenario: Failed request
- **WHEN** the request fails
- **THEN** no further request is made for 24 hours

### Requirement: The check never harms the run
The check SHALL NOT change the exit status, stdout or the page, SHALL NOT print errors, and SHALL
NOT delay the exit by more than one second from when it starts. The page SHALL be written and the
browser opened without waiting for it.

#### Scenario: Unreachable, slow or unreadable answer
- **WHEN** PyPI is unreachable, slow, or answers with something other than a plain `X.Y.Z` version
- **THEN** `git see` behaves as without the check

#### Scenario: Unusable cache
- **WHEN** the cached answer is corrupt or cannot be read or written
- **THEN** nothing is printed about it, and no request is made if the attempt cannot be recorded

### Requirement: Turning the check off
No request SHALL be made and no notice printed with `--offline`, when any value of the git
setting `see.updateCheck` is false or not a boolean, or unless the running code was installed by
`uv tool install` or `pipx install`.

#### Scenario: Offline
- **WHEN** `git see --offline` runs
- **THEN** there is no request and no notice

#### Scenario: Turned off in git settings
- **WHEN** `see.updateCheck` is `false`
- **THEN** there is no request and no notice

#### Scenario: Repository cannot turn it back on
- **WHEN** the global setting is `false` and the repository's own config says `true`
- **THEN** there is no request and no notice

#### Scenario: Checkout or editable install
- **WHEN** `git see` runs from a source checkout or an editable install
- **THEN** there is no request and no notice

#### Scenario: Temporary or other installation
- **WHEN** `git see` runs through `uvx` or `pipx run`, or was installed with plain pip
- **THEN** there is no request and no notice

### Requirement: Nothing about the user's work is sent
The request SHALL be a plain HTTPS GET of the package's public PyPI metadata, carrying nothing
about the repository or the user beyond the running `git see` version.

#### Scenario: Request contents
- **WHEN** the request is made
- **THEN** its URL is fixed and its only added header is a user agent of `git-see/<version>`
