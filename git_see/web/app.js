"use strict";
// Turns the view models into DOM. Repository text only ever reaches textContent.
(function () {
  /* global layout, decorations, rowView, statusView, segmentPath */
  const GAP = 14;
  const HEIGHT = 22;
  const SVG = "http://www.w3.org/2000/svg";
  const data = JSON.parse(document.getElementById("data").textContent);

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function svgEl(tag, attributes) {
    const node = document.createElementNS(SVG, tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  }

  function graph(row) {
    const columns = Math.max(row.col, ...row.segments.flatMap((s) => [s.from, s.to])) + 1;
    const svg = svgEl("svg", { class: "graph", width: columns * GAP, height: HEIGHT });
    const paths = new Map();
    for (const segment of row.segments) {
      const path = segmentPath(segment, GAP, HEIGHT);
      paths.set(segment.colour, (paths.get(segment.colour) || "") + path);
    }
    for (const [colour, d] of paths) svg.append(svgEl("path", { class: `c${colour}`, d }));
    const x = GAP / 2 + row.col * GAP;
    if (row.stub) {
      const d = `M${x} ${HEIGHT / 2}V${HEIGHT}`;
      svg.append(svgEl("path", { class: `c${row.colour} stub`, d }));
    }
    svg.append(svgEl("circle", { class: "node", cx: x, cy: HEIGHT / 2, r: 3.5 }));
    return svg;
  }

  function renderStatus() {
    const view = statusView(data);
    const bar = document.getElementById("status");
    bar.append(el("span", "repo", view.repo));
    bar.append(el("span", "generated", "generated " + view.generated));
    for (const warning of view.warnings) bar.append(el("span", "warning", "⚠ " + warning));
    document.title = `${view.repo} - git see ${view.generated}`;
  }

  function renderLog() {
    const refs = decorations(data);
    const rows = layout(data.commits, data.trunk && data.trunk.commit);
    const fragment = document.createDocumentFragment();
    data.commits.forEach((commit, i) => {
      const view = rowView(commit, refs.get(commit.h));
      const line = el("div", "row");
      line.dataset.hash = commit.h;
      line.append(graph(rows[i]), el("span", "hash", view.hash));
      for (const ref of view.refs) line.append(el("span", `ref ref-${ref.kind}`, ref.label));
      line.append(el("span", "subject", view.subject));
      fragment.append(line);
    });
    document.getElementById("log").replaceChildren(fragment);
  }

  renderStatus();
  renderLog();
})();
