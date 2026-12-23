# commit-graph Specification

## Purpose
The generated page shows repository history as a readable commit graph equivalent to `git lola`, working from a local file with no network access.

## Requirements

### Requirement: Usable on large histories
For a history of 10,000 commits and 200 branches the page SHALL be under 15 MB and finish drawing within 5 seconds on the development machine.

#### Scenario: Synthetic large history
- **WHEN** a page is generated from such a fixture
- **THEN** its size and load time are within those limits

### Requirement: Self-contained safe page
The page SHALL work when opened as a local file with no network requests, and repository content SHALL never be interpreted as markup or script.

#### Scenario: Hostile commit subject
- **WHEN** a subject or ref name contains `</script><img src=x onerror=alert(1)>`
- **THEN** it is shown as that literal text and nothing executes

### Requirement: Graph rows
The page SHALL show one row per commit in topological order with graph lines, abbreviated hash, ref decorations and subject, so that every parent link of a commit is a continuous line to the parent's row.

#### Scenario: Merge and fork
- **WHEN** a branch is merged back into its base
- **THEN** the merge row has lines to both parents and the branch line joins the base line at the fork commit

#### Scenario: Default branch is straight
- **WHEN** the repository has a default branch (first of the chosen remote's HEAD, `main`, `master`, then local `main`, `master`, then HEAD; the local branch instead when it is strictly ahead of the remote one)
- **THEN** its first-parent history is drawn in the leftmost column

#### Scenario: Truncated history
- **WHEN** a commit's parents are not in the data (shallow clone)
- **THEN** its line ends in a visible stub and the page still renders

### Requirement: Status bar
A bar that stays visible while scrolling SHALL show the repository name, the generation time with UTC offset, and, when `gh` data was not obtained or was truncated, or no GitHub remote was recognised, a visually distinct warning giving the reason.

#### Scenario: Offline generation
- **WHEN** the page was generated without `gh` data
- **THEN** the bar shows the warning

#### Scenario: Complete data
- **WHEN** `gh` data was obtained in full
- **THEN** no warning is shown
