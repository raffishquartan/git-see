# Spec Delta

## MODIFIED Requirements

### Requirement: Command invocation
`git see [<filter>...]` SHALL generate a page for the repository containing the current directory (including linked worktrees) and open it in the default browser, showing all history (`lola`) narrowed by the filters. `--lol` SHALL start in current-branch view. `--no-open` SHALL generate without opening. The path of the page SHALL be printed on stdout. `-h` SHALL print usage.

#### Scenario: Inside a repository
- **WHEN** `git see` runs inside a repository with commits
- **THEN** a page is written, its path printed and the browser opened

#### Scenario: Not a repository or no commits
- **WHEN** `git see` runs outside a repository, or in one with no commits
- **THEN** it exits non-zero with a one-line message and writes no page

#### Scenario: Unknown option
- **WHEN** an unknown option is given
- **THEN** it exits non-zero with usage

#### Scenario: Filter matching nothing
- **WHEN** a filter argument matches no ref or commit
- **THEN** it exits non-zero naming the argument and writes no page

#### Scenario: Browser cannot be opened
- **WHEN** no browser can be launched
- **THEN** the path is still printed, a warning goes to stderr and the exit status is zero
