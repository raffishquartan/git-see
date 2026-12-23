# commit-inspection Specification

## Purpose
Shows the details of one commit and how it relates to pull requests and to GitHub.

## Requirements

### Requirement: Side panel
Clicking a commit row SHALL highlight it and open a panel with the full hash, author, author and commit times, committer when different, full message, changed files and parents. Choosing a parent SHALL select and scroll to it. The panel SHALL be closable by button and Escape.

#### Scenario: Truncated or unavailable files
- **WHEN** the file list was capped or could not be read
- **THEN** the panel says so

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
