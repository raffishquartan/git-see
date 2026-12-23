"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { decorations, rowView, statusView, segmentPath } = require("../../git_see/web/view.js");

const data = {
  repo: "tool",
  generatedAt: "2026-01-02T03:04:05+01:00",
  head: { commit: "a1", branch: "refs/heads/main" },
  refs: [
    { name: "refs/tags/v1", kind: "tag", commit: "a1" },
    { name: "refs/remotes/origin/main", kind: "remote", commit: "a1" },
    { name: "refs/heads/main", kind: "branch", commit: "a1" },
    { name: "refs/stash", kind: "stash", commit: "b2" },
  ],
  github: { base: "https://github.com/a/b", reason: "" },
  prs: { status: "ok", reason: "" },
  filesAvailable: true,
};

test("decorations read like git, with HEAD first", () => {
  assert.deepStrictEqual(
    decorations(data).get("a1").map((r) => r.label),
    ["HEAD -> main", "origin/main", "tag: v1"],
  );
  assert.deepStrictEqual(decorations(data).get("b2"), [{ label: "stash", kind: "stash" }]);
});

test("detached HEAD is labelled on its commit", () => {
  const detached = { ...data, refs: [], head: { commit: "c3", branch: null } };
  assert.deepStrictEqual(decorations(detached).get("c3"), [{ label: "HEAD", kind: "head" }]);
});

test("a row shows the short hash and the subject only", () => {
  const view = rowView({ h: "0123456789abcdef", m: "subject\n\nbody" }, undefined);
  assert.deepStrictEqual(view, { hash: "01234567", subject: "subject", refs: [] });
});

test("complete data has no warnings", () => {
  assert.deepStrictEqual(statusView(data), {
    repo: "tool",
    generated: "2026-01-02 03:04:05 +01:00",
    warnings: [],
  });
});

for (const [name, change, expected] of [
  ["offline", { prs: { status: "unavailable", reason: "no network" } }, /messages only: no network/],
  ["skipped", { prs: { status: "skipped", reason: "--offline" } }, /messages only: --offline/],
  ["truncated", { prs: { status: "truncated", reason: "newest 1000" } }, /incomplete: newest/],
  ["no remote", { github: { base: null, reason: "none" }, prs: { status: "no-remote" } }, /No GitHub/],
  ["no files", { filesAvailable: false }, /file lists/i],
]) {
  test(`warns when ${name}`, () => {
    const { warnings } = statusView({ ...data, ...change });
    assert.strictEqual(warnings.length, 1);
    assert.match(warnings[0], expected);
  });
}

test("segment paths are straight in one column and curved between columns", () => {
  assert.strictEqual(segmentPath({ half: "top", from: 0, to: 0 }, 14, 22), "M7 0V11");
  assert.strictEqual(
    segmentPath({ half: "bottom", from: 0, to: 1 }, 14, 22),
    "M7 11C7 16.5 21 16.5 21 22",
  );
});
