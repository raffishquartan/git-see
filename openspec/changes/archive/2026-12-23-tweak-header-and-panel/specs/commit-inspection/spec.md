## MODIFIED Requirements

### Requirement: Side panel
Clicking a commit row SHALL highlight it and open a panel headed by `#` and the short hash, with the
pull request, author, commit time, committer when a different person, full message, changed files
and parents. The author time SHALL be shown only when it differs from the commit time. People SHALL
be shown as name and email without angle brackets. Choosing a parent SHALL select it and bring it
into view. The panel SHALL be closable by button and Escape.

#### Scenario: Truncated or unavailable files
- **WHEN** the file list was capped or could not be read
- **THEN** the panel says so

#### Scenario: No pull request
- **WHEN** no pull request brought the selected commit in
- **THEN** the panel reads "pull request: not a PR"

#### Scenario: Unchanged commit times
- **WHEN** author and commit times are equal
- **THEN** one time is shown, on the "committed" line

## ADDED Requirements

### Requirement: Copying and hints
The panel SHALL offer a copy button beside the short hash, each parent hash, the author name and the
author email, copying the text shown and saying whether it worked. Hovering the short hash SHALL
show the full hash, and hovering a parent SHALL say that clicking goes to it, both within a quarter
of a second.

#### Scenario: Copy an email
- **WHEN** the button beside the author email is pressed
- **THEN** the clipboard holds the email address alone
