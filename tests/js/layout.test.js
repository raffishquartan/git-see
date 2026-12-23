"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { layout } = require("../../git_see/web/layout.js");

const c = (h, ...p) => ({ h, p });
const cols = (rows) => rows.map((r) => r.col);
const segs = (row, half) =>
  row.segments.filter((s) => s.half === half).map((s) => `${s.from}>${s.to}`).sort();

test("linear history stays in one column", () => {
  const rows = layout([c("c", "b"), c("b", "a"), c("a")], "c");
  assert.deepStrictEqual(cols(rows), [0, 0, 0]);
  assert.deepStrictEqual(segs(rows[0], "top"), []);
  assert.deepStrictEqual(segs(rows[1], "top"), ["0>0"]);
  assert.deepStrictEqual(segs(rows[2], "bottom"), []);
});

test("merge draws both parents and the branch joins at the fork", () => {
  const rows = layout([c("m", "a", "s"), c("s", "a"), c("a")], "m");
  assert.deepStrictEqual(cols(rows), [0, 1, 0]);
  assert.deepStrictEqual(segs(rows[0], "bottom"), ["0>0", "0>1"]);
  assert.deepStrictEqual(segs(rows[2], "top"), ["0>0", "1>0"]);
});

test("the trunk keeps column 0 when another branch is newer", () => {
  const rows = layout([c("x", "a"), c("m", "a"), c("a")], "m");
  assert.deepStrictEqual(cols(rows), [1, 0, 0]);
  assert.deepStrictEqual(segs(rows[0], "top"), []);
});

test("a branch that merged the trunk tip in connects to column 0", () => {
  const rows = layout([c("x", "w", "m"), c("m", "w"), c("w")], "m");
  assert.deepStrictEqual(cols(rows), [1, 0, 0]);
  assert.deepStrictEqual(segs(rows[0], "bottom"), ["1>0", "1>1"]);
});

test("octopus merge opens a lane per parent", () => {
  const rows = layout([c("o", "a", "b", "d"), c("b", "a"), c("d", "a"), c("a")], "o");
  assert.deepStrictEqual(segs(rows[0], "bottom"), ["0>0", "0>1", "0>2"]);
});

test("several roots", () => {
  const rows = layout([c("b"), c("a")], "b");
  assert.deepStrictEqual(cols(rows), [0, 0]);
  assert.deepStrictEqual(segs(rows[1], "top"), []);
});

test("a missing parent ends in a stub and opens no lane", () => {
  const rows = layout([c("b", "gone"), c("a")], "b");
  assert.strictEqual(rows[0].stub, true);
  assert.deepStrictEqual(segs(rows[1], "top"), []);
});

test("every parent link is continuous from child row to parent row", () => {
  const commits = [
    c("h", "g", "e"), c("f", "d"), c("g", "d"), c("e", "c"), c("d", "c"), c("c", "b", "x"),
    c("x", "a"), c("b", "a"), c("a"),
  ];
  const rows = layout(commits, "h");
  for (let i = 1; i < rows.length; i++) {
    const out = new Set(rows[i - 1].segments.filter((s) => s.half === "bottom").map((s) => s.to));
    const into = new Set(rows[i].segments.filter((s) => s.half === "top").map((s) => s.from));
    assert.deepStrictEqual([...into].sort(), [...out].sort(), `between rows ${i - 1} and ${i}`);
  }
});

test("a shallow boundary has no parents and still ends in a stub", () => {
  const rows = layout([c("b", "a"), { h: "a", p: [], shallow: true }], "b");
  assert.strictEqual(rows[1].stub, true);
});
