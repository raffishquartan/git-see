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

  const shortHash = (hash) => hash.slice(0, 8);

  // Whether all of a row's box lies between `top` and `bottom` of the window.
  const onScreen = (box, top, bottom) => box.top >= top && box.bottom <= bottom;

  function rowView(commit, refs) {
    return { hash: shortHash(commit.h), subject: commit.s, refs: refs || [] };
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

  const openPrHeads = (items) =>
    new Map(
      items.filter((p) => p.state === "OPEN").map((p) => [p.headCommit, { n: p.number, url: p.url }]),
    );

  const encodePath = (path) => path.split("/").map(encodeURIComponent).join("/");
  const when = (time) => time.replace("T", " ").replace(/([+-]\d\d:\d\d|Z)$/, " $1");

  // The GitHub repository that has this commit, or null. Nothing else is ever linked.
  function baseOf(data, commit) {
    const base = commit && commit.on && data.github.remotes[commit.on];
    return base && base.startsWith("https://github.com/") ? base : null;
  }

  function panelRef(data, ref, base) {
    if (ref.kind === "tag") {
      const name = ref.name.slice("refs/tags/".length);
      // Tags were confirmed on the chosen repository only.
      const pushed = base && data.github.base && data.pushedTags.includes(ref.name);
      const url = pushed ? `${data.github.base}/releases/tag/${encodePath(name)}` : null;
      return { label: "tag: " + name, url };
    }
    // A remote branch links to its own repository.
    const [, remote, branch] = ref.name.match(/^refs\/remotes\/([^/]+)\/(.+)$/) || [];
    const own = base && remote ? baseOf(data, { on: remote }) : null;
    return { label: refLabel(ref), url: own ? `${own}/tree/${encodePath(branch)}` : null };
  }

  function panelView(data, commit, byHash) {
    const base = baseOf(data, commit);
    const link = (hash, path) => (baseOf(data, byHash.get(hash)) && base ? `${base}/${path}` : null);
    const files = (commit.files || []).map(([status, path]) => {
      const at = status === "D" ? commit.p[0] : commit.h;
      return { status, path, url: link(at, `blob/${at}/${encodePath(path)}`) };
    });
    let filesNote = "";
    if (!commit.files) filesNote = "File list unavailable";
    else if (commit.n > commit.files.length) {
      filesNote = `Showing ${commit.files.length} of ${commit.n} files`;
    }
    const samePerson = commit.an === commit.cn && commit.ae === commit.ce;
    return {
      hash: commit.h,
      short: shortHash(commit.h),
      url: base ? `${base}/commit/${commit.h}` : null,
      notice: base ? "" : "Not on the remote (as of the last fetch), so there are no GitHub links",
      author: { name: commit.an, email: commit.ae },
      // Git records both times; they differ only for an amended or rebased commit.
      authored: commit.at === commit.ct ? "" : when(commit.at),
      committer: samePerson ? null : { name: commit.cn, email: commit.ce },
      committed: when(commit.ct),
      message: commit.m,
      parents: commit.p.map((hash) => ({ hash, url: link(hash, `commit/${hash}`) })),
      files,
      filesNote,
      refs: data.refs
        .filter((r) => r.commit === commit.h && !r.alias_of)
        .map((r) => panelRef(data, r, base)),
    };
  }

  function distanceToSegment(x, y, ax, ay, bx, by) {
    const dx = bx - ax;
    const dy = by - ay;
    const length = dx * dx + dy * dy;
    const t = length ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / length)) : 0;
    return Math.hypot(x - ax - t * dx, y - ay - t * dy);
  }

  // Distance to the curve segmentPath draws, measured along a polyline through it.
  function distanceToCurve(x, y, segment, gap, height) {
    const x1 = gap / 2 + segment.from * gap;
    const x2 = gap / 2 + segment.to * gap;
    const y1 = segment.half === "top" ? 0 : height / 2;
    const y2 = y1 + height / 2;
    const mid = (y1 + y2) / 2;
    const point = (t) => {
      const u = 1 - t;
      return [
        x1 * (u ** 3 + 3 * u * u * t) + x2 * (3 * u * t * t + t ** 3),
        y1 * u ** 3 + mid * 3 * u * t + y2 * t ** 3,
      ];
    };
    let best = Infinity;
    let from = point(0);
    for (let step = 1; step <= 24; step++) {
      const to = point(step / 24);
      best = Math.min(best, distanceToSegment(x, y, ...from, ...to));
      from = to;
    }
    return best;
  }

  // What a click at (x, y) inside a row's graph means: a node, a line, or nothing.
  function hitTest(row, hash, x, y, gap, height) {
    if (Math.hypot(x - gap / 2 - row.col * gap, y - height / 2) <= 5) {
      return { child: hash, parent: null };
    }
    let best = null;
    let nearest = 5;
    for (const segment of row.segments) {
      const distance = distanceToCurve(x, y, segment, gap, height);
      if (distance <= nearest) {
        nearest = distance;
        best = segment;
      }
    }
    if (!best || !best.edges.length) return null;
    const [child, parent] = best.edges[0].split(">");
    return { child, parent };
  }

  const api = { decorations, rowView, statusView, segmentPath, panelView, hitTest, openPrHeads, onScreen, shortHash };
  if (typeof module !== "undefined") module.exports = api;
  else Object.assign(root, api);
})(this);
