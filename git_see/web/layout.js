"use strict";
// Pure lane layout for a commit list in topological order (children before parents).
// Each row gets its column and the line segments of its top and bottom halves.
(function (root) {
  const COLOURS = 6;

  function layout(commits, trunkTip) {
    const present = new Set(commits.map((c) => c.h));
    const lanes = [];
    let colour = 0;
    const newLane = (want, started) => ({ want, started, colour: colour++ % COLOURS });
    // Column 0 is held for the trunk until its tip is reached.
    if (present.has(trunkTip)) lanes[0] = newLane(trunkTip, false);

    const freeColumn = () => {
      let i = 0;
      while (lanes[i]) i++;
      return i;
    };

    return commits.map((commit) => {
      const segments = [];
      const incoming = [];
      lanes.forEach((lane, i) => {
        if (lane && lane.want === commit.h) incoming.push(i);
      });
      const col = incoming.length ? incoming[0] : freeColumn();
      const inherited = incoming.length ? lanes[col] : null;

      lanes.forEach((lane, i) => {
        if (!lane || !lane.started) return;
        const to = lane.want === commit.h ? col : i;
        segments.push({ half: "top", from: i, to, colour: lane.colour });
      });
      incoming.forEach((i) => {
        lanes[i] = null;
      });

      const passing = [];
      lanes.forEach((lane, i) => {
        if (lane && lane.started) passing.push(i);
      });

      const own = inherited ? inherited.colour : colour++ % COLOURS;
      let stub = Boolean(commit.shallow);
      commit.p.forEach((parent, n) => {
        if (!present.has(parent)) {
          stub = true;
          return;
        }
        if (n === 0) {
          lanes[col] = { want: parent, started: true, colour: own };
          segments.push({ half: "bottom", from: col, to: col, colour: own });
          return;
        }
        let to = lanes.findIndex((lane) => lane && lane.want === parent);
        if (to === -1) {
          to = freeColumn();
          lanes[to] = newLane(parent, true);
        }
        lanes[to].started = true;
        segments.push({ half: "bottom", from: col, to, colour: lanes[to].colour });
      });

      passing.forEach((i) => {
        segments.push({ half: "bottom", from: i, to: i, colour: lanes[i].colour });
      });
      return { col, colour: own, segments, stub };
    });
  }

  const api = { layout, COLOURS };
  if (typeof module !== "undefined") module.exports = api;
  else Object.assign(root, api);
})(this);
