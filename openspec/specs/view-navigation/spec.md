# view-navigation Specification

## Purpose
Lets the reader choose which history the page shows, follow one line through it, and return to any earlier view.

## Requirements

### Requirement: Filter matching
A filter is a space-separated list of arguments matched as `git lolf` matches them: an argument that names a revision is used as is, otherwise it is a shell glob over branch names; an argument without `origin/` also matches the same name under `origin/`; a leading `^` excludes. Shown commits are those reachable from the included tips and not from the excluded ones. The command line and the page SHALL match identically.

#### Scenario: Revision forms
- **WHEN** an argument is `HEAD`, `@`, a ref name in any form git accepts (tag before branch before remote, `origin` meaning its HEAD) or an unambiguous commit hash prefix of four or more characters, optionally followed by any chain of `~`, `~N`, `^`, `^N`
- **THEN** it is used as that revision

#### Scenario: Unsupported revision syntax
- **WHEN** an argument uses other git syntax (ranges, `@{...}`, `^{...}`, `:/`)
- **THEN** it is reported as unsupported and never treated as a glob

#### Scenario: Remote branches included
- **WHEN** the filter is `feat/* *rbac*`
- **THEN** it shows the same commits as `feat/* *rbac* origin/feat/* origin/*rbac*`

#### Scenario: Exclusion
- **WHEN** the filter is `feat/x ^main`
- **THEN** only commits on `feat/x` or `origin/feat/x` that are not on `main` are shown

### Requirement: View controls
The status bar SHALL offer a text box holding the filter (applied with Enter), a button turning the filter on and off, a button switching to current-branch (`lol`) view and back, and a toggle for the thread highlight mode. Current-branch view SHALL show what is reachable from HEAD alone. Entering a filter SHALL turn the filter on and leave current-branch view; pressing the filter button in current-branch view SHALL do the same; the button is disabled when the filter is empty.

#### Scenario: Unmatched argument typed
- **WHEN** an entered filter has an argument that matches nothing
- **THEN** an error names it and the view does not change

#### Scenario: Bookmarked filter no longer matches
- **WHEN** the URL's filter has an argument that matches nothing
- **THEN** all history is shown with the error

#### Scenario: Filter off and on
- **WHEN** the filter button is pressed twice
- **THEN** all history is shown and then the filtered history again, with the filter text unchanged

### Requirement: Jump to a ref
A dropdown labelled "jump to ..." SHALL list branches, remote branches and tags; choosing one SHALL
select its commit, open its panel, mark the row and bring it into view. If the current view hides
that commit, the view SHALL switch to all history first. Choosing the same ref again SHALL bring it
into view again, and the status bar SHALL never cover the target.

#### Scenario: Hidden tag
- **WHEN** a filtered view does not contain the chosen tag
- **THEN** the filter is turned off and the tagged row is selected and in view

### Requirement: Thread highlight
Clicking a graph line or node SHALL thicken a thread, and clicking it again SHALL restore it, without selecting the row. Lines SHALL be clickable at least 8 px wide. In the default mode the thread is that branch's own line, from its tip or merging commit down to the commit where it forked. In ancestors mode it is every line reachable downwards from the click.

#### Scenario: Stacked branches
- **WHEN** branch B is stacked on unmerged branch A and A's line is clicked
- **THEN** A's line is thick from A's tip to its fork, and B's own commits are not

#### Scenario: Base merged into a branch
- **WHEN** the line joining a merged-in base commit is clicked
- **THEN** that joining line and the base line from that commit are thick

#### Scenario: Merged branch
- **WHEN** a merged branch's line is clicked in the default mode
- **THEN** the line from the merge commit to the fork commit is thick and the base branch beyond it is not

### Requirement: View state in the URL
Every change of filter, filter on/off, view, thread, thread mode, selected commit and jumped-to ref SHALL add a browser history entry whose URL restores that view when reloaded or bookmarked. Back and forward SHALL restore both view and scroll position. A view change on 10,000 commits SHALL take under one second.

#### Scenario: Back after filtering
- **WHEN** the filter is changed and Back is pressed
- **THEN** the previous filter, commits and scroll position return

#### Scenario: Stale URL
- **WHEN** the URL names a commit or ref that is not in the page, or is malformed
- **THEN** that part is ignored and the page still renders

### Requirement: Selection stays in view
When a filter, view, jump, parent choice or page load leaves the selected commit off screen, the
page SHALL scroll to it. It SHALL NOT scroll when the row is already visible, on a graph line click
or thread mode change, or instead of the position that Back and Forward restore.

#### Scenario: Filter moves the selection
- **WHEN** turning the filter off moves the selected row off screen
- **THEN** the page scrolls to it

#### Scenario: Following a thread
- **WHEN** a graph line is clicked while the selected row is off screen
- **THEN** the page does not scroll

### Requirement: Single header row
The repository name, filter box, buttons, jump box and generation time SHALL share one header row
when the window is wide enough, with the filter box taking the spare width.

#### Scenario: Wide window
- **WHEN** the page is 1400 pixels wide
- **THEN** those controls are on one row and the filter box is narrower than at 1800 pixels
