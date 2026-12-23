"use strict";
const test = require("node:test");
const assert = require("node:assert");
const table = require("../fixtures/filter_cases.json");
const { select, ancestors } = require("../../git_see/web/filter.js");
const state = require("../../git_see/web/state.js");
const { layout } = require("../../git_see/web/layout.js");
const { owners, highlight, membership, threadTips, clearsThread } = require("../../git_see/web/threads.js");
const { panelView, hitTest, openPrHeads, onScreen } = require("../../git_see/web/view.js");

const hashOf = (name) => `${name.slice(1).padStart(4, "0")}`.padEnd(40, "a");

function tableData() {
  const commits = [...table.commits].reverse().map(([n, p]) => ({ h: hashOf(n), p: p.map(hashOf) }));
  const refs = Object.entries(table.refs).map(([name, n]) => ({
    name,
    commit: hashOf(n),
    kind: name.split("/")[1] === "heads" ? "branch" : name.split("/")[1].replace(/s$/, ""),
  }));
  refs.push({
    name: "refs/remotes/origin/HEAD",
    commit: hashOf(table.refs[table.originHead]),
    kind: "remote",
    alias_of: table.originHead,
  });
  return { commits, refs, head: { commit: hashOf(table.refs[table.head]), branch: table.head } };
}

const expand = (arg) => arg.replace(/\{(c\d+)\}/g, (_, n) => hashOf(n).slice(0, 7));

for (const item of table.cases) {
  test(`filter ${item.args.join(" ")}`, () => {
    const result = select(tableData(), item.args.map(expand));
    if (item.error) {
      assert.match(result.error, /no branch\/ref matches/);
      assert.ok(result.error.includes(item.error));
      return;
    }
    assert.strictEqual(result.error, undefined);
    assert.deepStrictEqual([...result.set].sort(), item.shows.map(hashOf).sort());
  });
}

for (const arg of table.unsupported) {
  test(`unsupported ${arg}`, () => {
    assert.match(select(tableData(), [arg]).error, /not supported/);
  });
}

const defaults = { filter: "feat/*", lol: false };

test("the default view has an empty URL", () => {
  assert.strictEqual(state.serialise(state.parse("", defaults), defaults), "#");
  assert.strictEqual(state.parse("", defaults).f, "feat/*");
});

test("state survives a round trip, including an emptied filter", () => {
  const made = {
    f: "", off: true, lol: true, ref: "refs/tags/v1", sel: "abc", t: "a..b", all: true,
  };
  assert.deepStrictEqual(state.parse(state.serialise(made, defaults), defaults), made);
});

test("malformed input is ignored", () => {
  assert.strictEqual(state.parse("#%E0%A4%A&&=&lol=maybe", defaults).lol, false);
});

test("view controls", () => {
  const start = state.parse("", defaults);
  assert.strictEqual(state.toggleFilter(start).off, true);
  assert.strictEqual(state.toggleFilter(state.toggleFilter(start)).off, false);
  const lol = state.toggleLol({ ...start, off: true });
  assert.strictEqual(lol.lol, true);
  assert.deepStrictEqual(state.toggleFilter(lol), { ...start, lol: false, off: false });
  assert.deepStrictEqual(state.applyFilter(lol, "  a  b "), { ...start, f: "a b" });
});

test("what is shown", () => {
  const data = tableData();
  const base = state.parse("", { filter: "", lol: false });
  assert.strictEqual(state.shown(data, base).set, null);
  assert.strictEqual(state.shown(data, { ...base, f: "v1" }).set.size, 2);
  assert.strictEqual(state.shown(data, { ...base, f: "v1", off: true }).set, null);
  const lol = state.shown(data, { ...base, f: "v1", lol: true }).set;
  assert.deepStrictEqual(lol, ancestors(data, [data.head.commit]));
  const bad = state.shown(data, { ...base, f: "nope" });
  assert.strictEqual(bad.set, null);
  assert.match(bad.error, /nope/);
});

test("jumping to a hidden ref shows all history", () => {
  const data = tableData();
  const filtered = { ...state.parse("", { filter: "v1", lol: false }) };
  const hidden = state.jump(data, filtered, "refs/heads/main");
  assert.deepStrictEqual([hidden.ref, hidden.off, hidden.lol], ["refs/heads/main", true, false]);
  assert.strictEqual(state.jump(data, filtered, "refs/tags/v1").off, false);
});

const c = (h, ...p) => ({ h, p });
// A stacked pair of branches (b on a) and a merged branch s, on trunk m.
const graph = [
  c("b2", "b1"),
  c("b1", "a2"),
  c("a2", "a1"),
  c("a1", "t1"),
  c("m2", "t1", "s2"),
  c("s2", "s1"),
  c("s1", "t1"),
  c("t1", "t0"),
  c("t0"),
];
const tips = ["b2", "a2", "m2"];
const thick = (click, all) => [...highlight(graph, owners(graph, "m2", tips), click, all)].sort();

test("a stacked branch's lower line is its own", () => {
  assert.deepStrictEqual(thick({ child: "a2", parent: "a1" }), ["a1>t1", "a2>a1"]);
  assert.deepStrictEqual(thick({ child: "b2", parent: "b1" }), ["b1>a2", "b2>b1"]);
});

test("a merged branch runs from the merge to the fork", () => {
  assert.deepStrictEqual(thick({ child: "s2", parent: "s1" }), ["m2>s2", "s1>t1", "s2>s1"]);
  assert.deepStrictEqual(thick({ child: "m2", parent: "s2" }), ["m2>s2", "s1>t1", "s2>s1"]);
  assert.deepStrictEqual(thick({ child: "m2", parent: "t1" }), ["m2>t1", "t1>t0"]);
});

test("the line from a merged-in base includes the base below it", () => {
  const merged = [c("f2", "f1", "m1"), c("f1", "m0"), c("m1", "m0"), c("m0")];
  const owned = owners(merged, "m1", ["f2"]);
  assert.deepStrictEqual(
    [...highlight(merged, owned, { child: "f2", parent: "m1" })].sort(),
    ["f2>m1", "m1>m0"],
  );
});

test("a node click takes its thread, ancestors mode takes everything below", () => {
  assert.deepStrictEqual(thick({ child: "a1", parent: null }), ["a1>t1", "a2>a1"]);
  assert.deepStrictEqual(thick({ child: "s2", parent: null }, true), ["s1>t1", "s2>s1", "t1>t0"]);
});

test("a commit hidden from the data highlights nothing", () => {
  assert.deepStrictEqual(thick({ child: "nope", parent: null }), []);
});

test("layout segments name the edges they carry, including shared lanes", () => {
  const rows = layout([c("m", "a", "s"), c("x", "s"), c("s", "a"), c("a")], "m");
  const edges = (i) => rows[i].segments.flatMap((s) => s.edges).sort();
  assert.deepStrictEqual(edges(0), ["m>a", "m>s"]);
  assert.ok(edges(2).includes("m>s") && edges(2).includes("x>s"));
  assert.ok(edges(3).includes("s>a") && edges(3).includes("m>a"));
});

test("hit testing finds the node, the nearest line, or nothing", () => {
  const rows = layout([c("m", "a", "s"), c("s", "a"), c("a")], "m");
  assert.deepStrictEqual(hitTest(rows[0], "m", 7, 11, 14, 22), { child: "m", parent: null });
  assert.deepStrictEqual(hitTest(rows[1], "s", 7, 3, 14, 22), { child: "m", parent: "a" });
  assert.deepStrictEqual(hitTest(rows[0], "m", 21, 21, 14, 22), { child: "m", parent: "s" });
  assert.strictEqual(hitTest(rows[0], "m", 60, 11, 14, 22), null);
});

test("pull request membership follows the graph, earliest merge first", () => {
  const history = [
    { ...c("m3", "m2", "f3"), pr: { n: 3, url: "u3" } },
    c("f3", "m2"),
    { ...c("m2", "m1", "f2"), pr: { n: 1, url: "u1" } },
    c("f2", "f1"),
    c("f1", "m1"),
    c("m1", "o1"),
    c("o1"),
    c("open2", "open1"),
    c("open1", "m1"),
  ];
  const items = [{ number: 9, url: "u9", state: "OPEN", headCommit: "open2" }];
  const of = (h) => membership(history, items, "m3", h);
  assert.deepStrictEqual(of("f1"), { n: 1, url: "u1" });
  assert.deepStrictEqual(of("f3"), { n: 3, url: "u3" });
  assert.deepStrictEqual(of("m3"), { n: 3, url: "u3" });
  assert.deepStrictEqual(of("open1"), { n: 9, url: "u9" });
  assert.strictEqual(of("m1"), null);
});

const data = {
  github: {
    base: "https://github.com/a/b",
    remotes: { origin: "https://github.com/a/b", upstream: "https://github.com/u/b" },
  },
  refs: [
    { name: "refs/remotes/origin/feat/x#1", kind: "remote", commit: "c2" },
    { name: "refs/remotes/origin/HEAD", kind: "remote", commit: "c2", alias_of: "x" },
    { name: "refs/tags/v1", kind: "tag", commit: "c2" },
    { name: "refs/tags/local", kind: "tag", commit: "c2" },
  ],
  pushedTags: ["refs/tags/v1"],
};
const commit = {
  h: "c2", p: ["c1"], on: "origin", s: "s", m: "s\n\nbody", an: "A", ae: "a@x",
  at: "2026-01-02T03:04:05+00:00", cn: "A", ce: "a@x", ct: "2026-01-02T03:04:05+00:00",
  files: [["M", "dir a/f?.txt"], ["D", "gone"]], n: 2,
};
const onRemote = new Map([["c1", { h: "c1", on: "origin" }], ["c2", commit]]);

test("panel links commit, parents, files, branches and pushed tags", () => {
  const view = panelView(data, commit, onRemote);
  assert.strictEqual(view.url, "https://github.com/a/b/commit/c2");
  assert.strictEqual(view.notice, "");
  assert.deepStrictEqual(view.parents, [{ hash: "c1", url: "https://github.com/a/b/commit/c1" }]);
  assert.strictEqual(view.files[0].url, "https://github.com/a/b/blob/c2/dir%20a/f%3F.txt");
  assert.strictEqual(view.files[1].url, "https://github.com/a/b/blob/c1/gone");
  assert.deepStrictEqual(view.refs, [
    { label: "origin/feat/x#1", url: "https://github.com/a/b/tree/feat/x%231" },
    { label: "tag: v1", url: "https://github.com/a/b/releases/tag/v1" },
    { label: "tag: local", url: null },
  ]);
  assert.strictEqual(view.committer, null);
});

test("an unpushed commit has no links and says so", () => {
  const view = panelView(data, { ...commit, on: null }, onRemote);
  assert.strictEqual(view.url, null);
  assert.match(view.notice, /not on the remote/i);
  const urls = [...view.parents, ...view.files, ...view.refs].map((x) => x.url).filter(Boolean);
  assert.deepStrictEqual(urls, []);
});

test("an upstream-only commit links to upstream", () => {
  const view = panelView(data, { ...commit, on: "upstream" }, onRemote);
  assert.strictEqual(view.url, "https://github.com/u/b/commit/c2");
});

test("a base outside github.com is never linked", () => {
  const hostile = { ...data, github: { base: null, remotes: { origin: "javascript:x" } } };
  assert.strictEqual(panelView(hostile, commit, onRemote).url, null);
});

test("capped and unavailable file lists are stated", () => {
  assert.match(panelView(data, { ...commit, n: 900 }, onRemote).filesNote, /2 of 900/);
  const none = panelView(data, { ...commit, files: null }, onRemote);
  assert.match(none.filesNote, /unavailable/);
});

test("open pull requests are marked at their head commit", () => {
  const items = [
    { number: 2, url: "u2", state: "OPEN", headCommit: "c2" },
    { number: 1, url: "u1", state: "MERGED", headCommit: "c1" },
  ];
  assert.deepStrictEqual([...openPrHeads(items)], [["c2", { n: 2, url: "u2" }]]);
});

test("a tag on an upstream-only commit is not linked there", () => {
  const view = panelView(data, { ...commit, on: "upstream" }, onRemote);
  assert.strictEqual(view.refs.find((r) => r.label === "tag: v1").url, "https://github.com/a/b/releases/tag/v1");
});

test("a lagging remote branch or a tag does not cut a line short", () => {
  const history = [c("f4", "f3"), c("f3", "f2"), c("f2", "f1"), c("f1", "m1"), c("m1")];
  const refs = [
    { name: "refs/heads/feat", kind: "branch", commit: "f4" },
    { name: "refs/remotes/origin/feat", kind: "remote", commit: "f2" },
    { name: "refs/tags/mid", kind: "tag", commit: "f1" },
  ];
  assert.deepStrictEqual(threadTips(history, refs), ["f4"]);
  const owned = owners(history, "m1", threadTips(history, refs));
  assert.strictEqual(highlight(history, owned, { child: "f4", parent: "f3" }).size, 4);
});

test("differently named stacked branches keep their own tips", () => {
  const refs = ["b2", "a2"].map((commit, i) => ({ name: `refs/heads/x${i}`, kind: "branch", commit }));
  assert.deepStrictEqual(threadTips(graph, refs).sort(), ["a2", "b2"]);
});

test("clicking anywhere on a thick line clears it, except in ancestors mode", () => {
  const edges = new Set(["a2>a1", "a1>t1"]);
  assert.ok(clearsThread(edges, { child: "a1", parent: "t1" }, false, "a2..a1", "a1..t1"));
  assert.ok(clearsThread(edges, { child: "a1", parent: null }, false, "a2..a1", "a1"));
  assert.ok(!clearsThread(edges, { child: "b2", parent: "b1" }, false, "a2..a1", "b2..b1"));
  assert.ok(!clearsThread(edges, { child: "a1", parent: "t1" }, true, "a2..a1", "a1..t1"));
  assert.ok(clearsThread(edges, { child: "a1", parent: "t1" }, true, "a1..t1", "a1..t1"));
});

test("stacked open pull requests: the lower one wins", () => {
  const items = [
    { number: 11, url: "u11", state: "OPEN", headCommit: "b2" },
    { number: 10, url: "u10", state: "OPEN", headCommit: "a2" },
  ];
  assert.deepStrictEqual(membership(graph, items, "m2", "a1"), { n: 10, url: "u10" });
});

test("a line spanning several columns can be clicked along its whole curve", () => {
  const row = { col: 0, segments: [{ half: "bottom", from: 0, to: 6, edges: ["a>b"] }] };
  const [x0, x3, y0, y3, mid] = [7, 91, 11, 22, 16.5];
  for (let t = 0.1; t < 1; t += 0.1) {
    const u = 1 - t;
    const x = x0 * (u ** 3 + 3 * u * u * t) + x3 * (3 * u * t * t + t ** 3);
    const y = y0 * u ** 3 + mid * 3 * u * t + y3 * t ** 3;
    assert.ok(hitTest(row, "h", x, y - 3, 14, 22), `missed at t=${t.toFixed(1)}`);
  }
});

test("a remote branch links to its own repository", () => {
  const both = {
    ...data,
    refs: [{ name: "refs/remotes/upstream/main", kind: "remote", commit: "c2" }],
  };
  assert.strictEqual(panelView(both, commit, onRemote).refs[0].url, "https://github.com/u/b/tree/main");
});

test("the panel heads a commit with its short hash and splits names from addresses", () => {
  const view = panelView(data, { ...commit, h: "0123456789abcdef" }, onRemote);
  assert.strictEqual(view.short, "01234567");
  assert.deepStrictEqual(view.author, { name: "A", email: "a@x" });
  assert.strictEqual(view.committer, null);
});

test("the author time shows only when it differs from the commit time", () => {
  assert.strictEqual(panelView(data, commit, onRemote).authored, "");
  const amended = panelView(data, { ...commit, ct: "2026-01-03T00:00:00+00:00" }, onRemote);
  assert.strictEqual(amended.authored, "2026-01-02 03:04:05 +00:00");
  assert.strictEqual(amended.committed, "2026-01-03 00:00:00 +00:00");
  assert.strictEqual(amended.committer, null);
});

test("a committer who is another person is named", () => {
  const view = panelView(data, { ...commit, cn: "B", ce: "b@x" }, onRemote);
  assert.deepStrictEqual(view.committer, { name: "B", email: "b@x" });
});

test("jumping selects the ref's commit", () => {
  const data = tableData();
  const ref = data.refs.find((r) => r.name === "refs/heads/main");
  const next = state.jump(data, { f: "", off: false, lol: false, sel: "" }, ref.name);
  assert.strictEqual(next.sel, ref.commit);
  assert.strictEqual(next.ref, ref.name);
});

test("a row is on screen only when all of it shows below the header", () => {
  assert.strictEqual(onScreen({ top: 40, bottom: 62 }, 40, 600), true);
  assert.strictEqual(onScreen({ top: 39, bottom: 61 }, 40, 600), false);
  assert.strictEqual(onScreen({ top: 590, bottom: 612 }, 40, 600), false);
});
