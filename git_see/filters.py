"""`git lolf` filter matching over collected history.

web/filter.js implements the same rules for the page; tests/fixtures/filter_cases.json keeps
the two, and the original shell script, in step.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from git_see.model import History

_UNSUPPORTED = re.compile(r"\.\.|@\{|\^\{|^:|\[\[[:=.]")
_SUFFIX = re.compile(r"^(.*?)((?:[~^][0-9]*)*)$")
_STEP = re.compile(r"([~^])([0-9]*)")
_HEX = re.compile(r"^[0-9a-f]{4,40}$")


class FilterError(Exception):
    """A filter argument cannot be used; the message names it."""


def _glob(pattern: str) -> re.Pattern[str]:
    """A shell `case` pattern, where * also matches '/'."""
    out, i = [], 0
    while i < len(pattern):
        char = pattern[i]
        end = pattern.find("]", i + 2) if char == "[" else -1
        if char == "*":
            out.append(".*")
        elif char == "?":
            out.append(".")
        elif end != -1:
            body = pattern[i + 1 : end]
            negate = body[0] in "!^"
            body = body[1:] if negate else body
            escaped = body.replace("\\", "\\\\").replace("[", "\\[")
            out.append(f"[{'^' if negate else ''}{escaped}]")
            i = end
        elif char == "\\" and i + 1 < len(pattern):
            i += 1
            out.append(re.escape(pattern[i]))
        else:
            out.append(re.escape(char))
        i += 1
    try:
        return re.compile("".join(out), re.S)
    except re.error:  # e.g. a reversed range; the shell matches nothing with it
        return re.compile(r"(?!)")


class _Index:
    def __init__(self, history: History) -> None:
        self.parents = {c.hash: c.parents for c in history.commits}
        self.refs = {r.name: r.commit for r in history.refs}
        self.head = history.head_commit
        self.locals = {
            name[len("refs/heads/") :]: commit
            for name, commit in self.refs.items()
            if name.startswith("refs/heads/")
        }
        self.origin = {
            name[len("refs/remotes/") :]: commit
            for name, commit in self.refs.items()
            if name.startswith("refs/remotes/origin/") and name != "refs/remotes/origin/HEAD"
        }

    def _named(self, base: str) -> str | None:
        if base in ("HEAD", "@"):
            return self.head
        candidates = [base] if base.startswith("refs/") else []
        candidates += [f"refs/{base}", f"refs/tags/{base}", f"refs/heads/{base}"]
        candidates += [f"refs/remotes/{base}", f"refs/remotes/{base}/HEAD"]
        for name in candidates:
            if name in self.refs:
                return self.refs[name]
        if _HEX.match(base):
            found = [h for h in self.parents if h.startswith(base)]
            if len(found) == 1:
                return found[0]
        return None

    def revision(self, text: str) -> str | None:
        parts = _SUFFIX.match(text)
        if not parts:
            return None
        commit = self._named(parts.group(1))
        for operator, digits in _STEP.findall(parts.group(2)):
            count = int(digits[:9]) if digits else 1
            steps, parent = (count, 0) if operator == "~" else (min(count, 1), count - 1)
            for _ in range(steps):
                parents = self.parents.get(commit or "", [])
                if parent >= len(parents):
                    return None
                commit = parents[parent]
        return commit

    def pick(self, revision: str, pattern: str, pools: Iterable[dict[str, str]]) -> list[str]:
        commit = self.revision(revision)
        if commit:
            return [commit]
        matcher = _glob(pattern)
        return [c for pool in pools for name, c in pool.items() if matcher.fullmatch(name)]

    def tips(self, arg: str) -> list[str]:
        if arg.startswith("origin/"):
            return self.pick(arg, arg, [self.locals, self.origin])
        if arg == "HEAD" or re.match(r"HEAD[~^:@]", arg):
            return self.pick(arg, arg, [self.locals])
        remote = self.pick(f"refs/remotes/origin/{arg}", f"origin/{arg}", [self.origin])
        return remote + self.pick(arg, arg, [self.locals])

    def ancestors(self, tips: Iterable[str]) -> set[str]:
        seen: set[str] = set()
        queue = list(tips)
        while queue:
            commit = queue.pop()
            if commit in seen or commit not in self.parents:
                continue
            seen.add(commit)
            queue.extend(self.parents[commit])
        return seen


def select(history: History, args: list[str]) -> set[str]:
    """Hashes of the commits `git lolf <args>` would show."""
    index = _Index(history)
    include: list[str] = []
    exclude: list[str] = []
    for arg in args:
        negated = arg.startswith("^")
        body = arg[1:] if negated else arg
        if _UNSUPPORTED.search(body):
            raise FilterError(f"revision syntax not supported: {arg}")
        tips = index.tips(body)
        if not tips:
            raise FilterError(f"no branch/ref matches: {arg}")
        (exclude if negated else include).extend(tips)
    return index.ancestors(include) - index.ancestors(exclude)
