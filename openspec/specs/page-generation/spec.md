# page-generation Specification

## Purpose
Running `git see` turns the current repository's history into a bookmarkable static web page kept in a self-pruning cache.

## Requirements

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

### Requirement: History collected
The page data SHALL contain every commit listed by `git log --all` (plus HEAD when it resolves to a commit), in topological order, with parents, author, committer, both times, full message and changed files (status and path, against the first parent for merges). Collection SHALL NOT fetch from any remote, including lazy fetches in partial clones.

#### Scenario: Unborn HEAD in a repository with history
- **WHEN** HEAD is an orphan branch with no commit but other refs have commits
- **THEN** the page is generated

#### Scenario: Bare repository
- **WHEN** the command runs in a bare repository
- **THEN** the page is generated and named after the git directory

#### Scenario: Shallow clone
- **WHEN** the repository is shallow
- **THEN** boundary commits are marked as truncated, not as roots, and their file lists as unavailable

#### Scenario: Files cannot be read
- **WHEN** a partial clone lacks the objects needed to list changed files
- **THEN** the page is still generated and records that file lists are unavailable

#### Scenario: Very large commit
- **WHEN** a commit changes more than 500 files
- **THEN** 500 are kept and the total count is recorded

#### Scenario: Non-UTF-8 content
- **WHEN** a message, name or path is not valid UTF-8
- **THEN** the page is generated with replacement characters

### Requirement: Refs and stable collection
The page data SHALL contain every ref (full name, kind, commit it peels to), HEAD (commit, and branch or detached) and the default branch. The result SHALL NOT depend on user git settings or the subdirectory the command runs from. A repository with no commits is one whose history listing is empty.

#### Scenario: Hostile git settings
- **WHEN** `log.showSignature`, `diff.relative` or `log.showRoot=false` is configured
- **THEN** the data is the same as without them

### Requirement: Remote presence
The command SHALL choose the GitHub remote (`origin` if it is on github.com, else the first that is; URLs after `insteadOf` rewriting, SSH host aliases resolved) and mark each commit as on that remote when it is reachable from that remote's tracking refs.

#### Scenario: Unpushed commit
- **WHEN** a commit is not reachable from any tracking ref of the chosen remote
- **THEN** it is marked as not on the remote

#### Scenario: No GitHub remote
- **WHEN** no remote points at github.com
- **THEN** no commit is marked as on the remote, no GitHub base URL is recorded and the reason is recorded for display

#### Scenario: Credentials in a remote URL
- **WHEN** the remote URL contains a user name or token
- **THEN** none of it appears in the page

### Requirement: Pull request data
The command SHALL ask `gh` for pull requests (all states, newest 1000) with a time limit, from the `upstream` GitHub remote if there is one, else the parent if the chosen remote is a fork, else the chosen remote. The command and SHALL always also recognise GitHub's `Merge pull request #N` merge subjects and `(#N)` squash suffixes. When `gh` data is not obtained, the page SHALL record why. `--offline` SHALL skip `gh`.

#### Scenario: gh unavailable
- **WHEN** `gh` is missing, not signed in, offline, times out or returns unreadable output
- **THEN** the page is generated from commit messages only, the reason is recorded and printed to stderr

#### Scenario: Result truncated
- **WHEN** `gh` returns as many pull requests as the limit
- **THEN** the page records that older pull requests may be missing

### Requirement: Pull request matching
For each pull request the page SHALL record number, URL, title, state, merge time, merge commit, head and base branch names, head commit and whether it is cross-repository. A commit SHALL be matched by merge commit first, then by message number.

#### Scenario: Squash merge
- **WHEN** a commit is a pull request's merge commit and its message names no number
- **THEN** it is matched to that pull request

### Requirement: Page cache
Pages SHALL be written to `$XDG_CACHE_HOME/git-see` (default `~/.cache/git-see`), readable only by the user, under a new name each run. Each run SHALL delete git-see pages in that directory older than 30 days and nothing else.

#### Scenario: Old and unrelated files
- **WHEN** the cache holds a 31-day-old page, a 29-day-old page and an unrelated file
- **THEN** only the 31-day-old page is deleted

#### Scenario: Two runs in one second
- **WHEN** two pages are generated for one repository within a second
- **THEN** both are kept

#### Scenario: Cache not writable
- **WHEN** the page cannot be written
- **THEN** the command exits non-zero with a message and leaves no partial file

### Requirement: Version option
`git see -v` and `git see --version` SHALL print `git-see <version>` on stdout and exit 0, where the
version is that of the code running, or `unknown` when neither package metadata nor a
`git-see` `pyproject.toml` describes it. An unknown option SHALL still be a usage error. They SHALL NOT need a git repository, make a network request,
write a page or open a browser.

#### Scenario: Installed copy
- **WHEN** `git see --version` runs from an installed package
- **THEN** it prints `git-see` and the installed package's version

#### Scenario: Checkout beside another installed copy
- **WHEN** a checkout runs with `-v` while a different version of the package is installed
- **THEN** it prints the version in the checkout's `pyproject.toml`

#### Scenario: Outside a repository
- **WHEN** `git see -v` runs in a directory that is not a git repository
- **THEN** it prints the version and exits 0

#### Scenario: Version cannot be determined
- **WHEN** the code is neither installed nor beside a `git-see` `pyproject.toml`
- **THEN** it prints `git-see unknown`

#### Scenario: Unknown option
- **WHEN** `git see --nope --version` runs
- **THEN** it exits 2 with a usage message
