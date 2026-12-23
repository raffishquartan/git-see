# Tasks

## 1. Command line

- [ ] 1.1 `filters.py`, the shared case table and the differential test against `lolf.sh`; verify with pytest
- [ ] 1.2 Collected data: symref aliases, `upstream` reachability, pushed tags, badge suppression rules; verify with pytest
- [ ] 1.3 `git see <filter>...` and `--lol`, initial view in page data; verify with pytest, including an unmatched argument

## 2. Pure browser modules

- [ ] 2.1 `filter.js` (matching, visible set, visible trunk) against the shared table; `node --test`
- [ ] 2.2 `state.js` (parse, serialise, defaults, malformed input); `node --test`
- [ ] 2.3 `threads.js` and edge-carrying layout segments (both modes, merge edges, shared lanes, PR membership); `node --test`
- [ ] 2.4 `links.js` and panel/badge view models (not on remote, deleted files, encoding, hostile URL); `node --test`

## 3. Page

- [ ] 3.1 Controls, re-render, history and scroll restoration; verify in headless Chrome: filter, Back, Forward, scroll restored, reload of a copied URL
- [ ] 3.2 Side panel, badges, thread overlay; verify in headless Chrome against a real repository: line click, node click, row click, badge, Escape, ref jump twice
- [ ] 3.3 Re-measure the 10,000 commit fixture: load and view change under the limits

## 4. Documentation

- [ ] 4.1 README usage for filters (including quoting globs in zsh), page controls and URL bookmarks; verify each command
