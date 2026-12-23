"use strict";
// Which edges belong to one line of history, and which pull request brought a commit in.
(function (root) {
  const edge = (child, parent) => `${child}>${parent}`;

  // Each commit is owned by one thread: a first-parent chain that stops where another
  // thread has already claimed. Claim order decides who owns shared history.
  function owners(commits, trunkTip, refTips) {
    const byHash = new Map(commits.map((c) => [c.h, c]));
    const owner = new Map();
    const tips = new Map();
    const claim = (start) => {
      let at = start;
      while (byHash.has(at) && !owner.has(at)) {
        owner.set(at, start);
        tips.set(start, start);
        at = byHash.get(at).p[0];
      }
    };
    claim(trunkTip);
    const oldestFirst = [...commits].reverse();
    for (const commit of oldestFirst) commit.p.slice(1).forEach(claim);
    const refs = new Set(refTips);
    for (const commit of oldestFirst) if (refs.has(commit.h)) claim(commit.h);
    for (const commit of commits) claim(commit.h);
    return { owner, tips, byHash, trunk: trunkTip };
  }

  // The first-parent edges of one thread from `start` down to where it leaves it.
  function chain(owned, start) {
    const edges = [];
    const thread = owned.owner.get(start);
    let at = start;
    while (owned.owner.get(at) === thread) {
      const parent = owned.byHash.get(at).p[0];
      if (!owned.byHash.has(parent)) break;
      edges.push(edge(at, parent));
      at = parent;
    }
    return edges;
  }

  function wholeThread(commits, owned, thread) {
    const edges = chain(owned, thread);
    if (thread === owned.trunk) return edges;
    for (const commit of commits) {
      if (commit.p.slice(1).includes(thread)) edges.push(edge(commit.h, thread));
    }
    return edges;
  }

  function below(owned, start) {
    const edges = [];
    const seen = new Set();
    const queue = [start];
    while (queue.length) {
      const at = queue.pop();
      if (seen.has(at) || !owned.byHash.has(at)) continue;
      seen.add(at);
      for (const parent of owned.byHash.get(at).p) {
        if (!owned.byHash.has(parent)) continue;
        edges.push(edge(at, parent));
        queue.push(parent);
      }
    }
    return edges;
  }

  // click is {child, parent}; parent is null for a node.
  function highlight(commits, owned, click, all) {
    const child = owned.byHash.get(click.child);
    const parent = click.parent;
    if (!child || (parent && !owned.byHash.has(parent))) return new Set();
    if (all) {
      const first = parent ? [edge(click.child, parent)] : [];
      return new Set(first.concat(below(owned, parent || click.child)));
    }
    if (!parent || parent === child.p[0]) {
      return new Set(wholeThread(commits, owned, owned.owner.get(click.child)));
    }
    const thread = owned.owner.get(parent);
    if (thread === parent && thread !== owned.trunk) {
      return new Set(wholeThread(commits, owned, thread));
    }
    return new Set([edge(click.child, parent), ...chain(owned, parent)]);
  }

  // {n, url} of the earliest pull request that brought `hash` in, or null.
  function membership(commits, items, trunkTip, hash) {
    const at = new Map(commits.map((c, i) => [c.h, i]));
    if (!at.has(hash)) return null;
    const limit = at.get(hash);
    if (commits[limit].pr) return commits[limit].pr;
    // Ancestors come later in the list, so nothing past the target row can lead to it.
    const reaches = (start) => {
      const seen = new Set();
      const queue = [start];
      while (queue.length) {
        const h = queue.pop();
        const i = at.get(h);
        if (h === hash) return true;
        if (i === undefined || i > limit || seen.has(h)) continue;
        seen.add(h);
        queue.push(...commits[i].p);
      }
      return false;
    };
    for (let i = limit - 1; i >= 0; i--) {
      const merge = commits[i];
      if (merge.pr && merge.p.length > 1 && reaches(merge.p[1]) && !reaches(merge.p[0])) {
        return merge.pr;
      }
    }
    const open = items.find(
      (p) => p.state === "OPEN" && reaches(p.headCommit) && !reaches(trunkTip),
    );
    return open ? { n: open.number, url: open.url } : null;
  }

  const api = { owners, highlight, membership };
  if (typeof module !== "undefined") module.exports = api;
  else Object.assign(root, api);
})(this);
