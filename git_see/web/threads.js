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
    const index = commits.findIndex((c) => c.h === hash);
    if (index < 0) return null;
    if (commits[index].pr) return commits[index].pr;
    // Every commit that reaches the target, found in one pass: parents come later in the list.
    const reaching = new Set([hash]);
    for (let i = index - 1; i >= 0; i--) {
      if (commits[i].p.some((p) => reaching.has(p))) reaching.add(commits[i].h);
    }
    for (let i = index - 1; i >= 0; i--) {
      const { pr, p } = commits[i];
      if (pr && p.length > 1 && reaching.has(p[1]) && !reaching.has(p[0])) return pr;
    }
    if (reaching.has(trunkTip)) return null;
    // Of stacked open requests, the lowest one (its head is furthest down the list).
    const row = new Map(commits.map((c, i) => [c.h, i]));
    const open = items
      .filter((p) => p.state === "OPEN" && reaching.has(p.headCommit))
      .sort((a, b) => row.get(b.headCommit) - row.get(a.headCommit))[0];
    return open ? { n: open.number, url: open.url } : null;
  }

  // Branch tips that may own a line. Tags do not, and of the copies of one branch
  // (local and remote) only those no other copy already contains.
  function threadTips(commits, refs) {
    const parents = new Map(commits.map((c) => [c.h, c.p]));
    const contains = (tip, other) => {
      const seen = new Set();
      const queue = [tip];
      while (queue.length) {
        const at = queue.pop();
        if (at === other) return true;
        if (seen.has(at) || !parents.has(at)) continue;
        seen.add(at);
        queue.push(...parents.get(at));
      }
      return false;
    };
    const branches = new Map();
    for (const ref of refs) {
      if ((ref.kind !== "branch" && ref.kind !== "remote") || ref.alias_of) continue;
      const name = ref.name.replace(/^refs\/(heads|remotes\/[^/]+)\//, "");
      if (!branches.has(name)) branches.set(name, new Set());
      branches.get(name).add(ref.commit);
    }
    const tips = new Set();
    for (const copies of branches.values()) {
      for (const tip of copies) {
        if (![...copies].some((other) => other !== tip && contains(other, tip))) tips.add(tip);
      }
    }
    return [...tips];
  }

  // Whether this click undoes the current highlight. `current` and `next` are URL values.
  function clearsThread(edges, click, all, current, next) {
    if (current === next) return true;
    if (all || !current) return false;
    if (click.parent) return edges.has(edge(click.child, click.parent));
    return [...edges].some((e) => e.startsWith(`${click.child}>`));
  }

  const api = { owners, highlight, membership, threadTips, clearsThread };
  if (typeof module !== "undefined") module.exports = api;
  else Object.assign(root, api);
})(this);
