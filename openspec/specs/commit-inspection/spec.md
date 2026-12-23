# commit-inspection Specification

## Purpose
Shows the details of one commit and how it relates to pull requests and to GitHub.

## Requirements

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

### Requirement: GitHub links
A commit is on GitHub when a tracking ref of the chosen or `upstream` remote reaches it; links use whichever has it. For a commit on GitHub the panel SHALL link the commit, its parents that are on the remote, its files at that commit (deleted files at the first parent), remote branches and pushed tags pointing at it and its pull request, each opening in a new tab. For a commit not on the remote it SHALL show no commit, parent, file or branch links and say why.

#### Scenario: Unpushed commit
- **WHEN** an unpushed commit is selected
- **THEN** the panel states it is not on the remote and contains no GitHub commit or file links

### Requirement: Pull request badges
A commit that merged a pull request SHALL carry a badge with its number that opens the pull request in a new tab. An open pull request's head commit SHALL carry a distinct badge. The panel SHALL name and link the earliest pull request that brought the commit in: reachable from the merge's second parent and not its first, or for an open one, from its head and not the default branch.

#### Scenario: Reused branch
- **WHEN** a branch gained commits after pull request 1 merged it
- **THEN** the earlier commits still name pull request 1

#### Scenario: Number only in the message
- **WHEN** the commit is not on GitHub, or `gh` returned a complete list without that number
- **THEN** no badge or link is made from the number

#### Scenario: Merge commit badge
- **WHEN** the badge on `Merge pull request #12 ...` is clicked
- **THEN** pull request 12 opens in a new tab and the row selection does not change

### Requirement: Copying and hints
The panel SHALL offer a copy button beside the short hash, each parent hash, the author name and the
author email, copying the text shown and saying whether it worked. Hovering the short hash SHALL
show the full hash, and hovering a parent SHALL say that clicking goes to it, both within a quarter
of a second.

#### Scenario: Copy an email
- **WHEN** the button beside the author email is pressed
- **THEN** the clipboard holds the email address alone
