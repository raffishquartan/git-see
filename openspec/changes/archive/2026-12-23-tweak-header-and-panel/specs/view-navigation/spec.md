## MODIFIED Requirements

### Requirement: Jump to a ref
A dropdown labelled "jump to ..." SHALL list branches, remote branches and tags; choosing one SHALL
select its commit, open its panel, mark the row and bring it into view. If the current view hides
that commit, the view SHALL switch to all history first. Choosing the same ref again SHALL bring it
into view again, and the status bar SHALL never cover the target.

#### Scenario: Hidden tag
- **WHEN** a filtered view does not contain the chosen tag
- **THEN** the filter is turned off and the tagged row is selected and in view

## ADDED Requirements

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
