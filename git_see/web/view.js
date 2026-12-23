"use strict";
// Pure view models: what each part of the page says, without any DOM.
(function (root) {
  const ORDER = { head: 0, branch: 1, remote: 2, tag: 3, stash: 4, other: 5 };

  function refLabel(ref) {
    if (ref.kind === "branch") return ref.name.replace("refs/heads/", "");
    if (ref.kind === "remote") return ref.name.replace("refs/remotes/", "");
    if (ref.kind === "tag") return "tag: " + ref.name.replace("refs/tags/", "");
    return ref.name.replace("refs/", "");
  }

  function decorations(data) {
    const byCommit = new Map();
    const add = (commit, item) => {
      if (!byCommit.has(commit)) byCommit.set(commit, []);
      byCommit.get(commit).push(item);
    };
    for (const ref of data.refs) {
      const isHead = ref.name === data.head.branch;
      const label = isHead ? "HEAD -> " + refLabel(ref) : refLabel(ref);
      add(ref.commit, { label, kind: isHead ? "head" : ref.kind });
    }
    if (data.head.commit && !data.head.branch) {
      add(data.head.commit, { label: "HEAD", kind: "head" });
    }
    for (const items of byCommit.values()) items.sort((a, b) => ORDER[a.kind] - ORDER[b.kind]);
    return byCommit;
  }

  function rowView(commit, refs) {
    return { hash: commit.h.slice(0, 8), subject: commit.m.split("\n", 1)[0], refs: refs || [] };
  }

  function statusView(data) {
    const warnings = [];
    const { status, reason } = data.prs;
    if (!data.github.base) warnings.push("No GitHub remote: " + data.github.reason);
    else if (status === "unavailable" || status === "skipped") {
      warnings.push("gh not used, PRs from commit messages only: " + reason);
    } else if (status === "truncated") warnings.push("PR data incomplete: " + reason);
    if (!data.filesAvailable) warnings.push("File lists unavailable in this clone");
    const generated = data.generatedAt.replace("T", " ").replace(/([+-]\d\d:\d\d)$/, " $1");
    return { repo: data.repo, generated, warnings };
  }

  // One half-row line from column `from` to column `to`.
  function segmentPath(segment, gap, height) {
    const x1 = gap / 2 + segment.from * gap;
    const x2 = gap / 2 + segment.to * gap;
    const y1 = segment.half === "top" ? 0 : height / 2;
    const y2 = y1 + height / 2;
    if (x1 === x2) return `M${x1} ${y1}V${y2}`;
    const mid = (y1 + y2) / 2;
    return `M${x1} ${y1}C${x1} ${mid} ${x2} ${mid} ${x2} ${y2}`;
  }

  const api = { decorations, rowView, statusView, segmentPath };
  if (typeof module !== "undefined") module.exports = api;
  else Object.assign(root, api);
})(this);
