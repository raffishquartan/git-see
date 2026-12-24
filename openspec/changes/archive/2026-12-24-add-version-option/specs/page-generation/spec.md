## ADDED Requirements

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
