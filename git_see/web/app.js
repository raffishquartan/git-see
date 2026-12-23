"use strict";
// DOM, events and history. Repository text only ever reaches textContent.
(function () {
  /* global layout, decorations, rowView, statusView, segmentPath, panelView, hitTest,
     openPrHeads, onScreen, shortHash, viewState, owners, highlight, membership, threadTips,
     clearsThread */
  const GAP = 14;
  const HEIGHT = 22;
  const SVG = "http://www.w3.org/2000/svg";
  const data = JSON.parse(document.getElementById("data").textContent);
  const byHash = new Map(data.commits.map((c) => [c.h, c]));
  const trunkTip = data.trunk && data.trunk.commit;
  const refs = decorations(data);
  const openHeads = openPrHeads(data.prs.items);
  const $ = (id) => document.getElementById(id);

  let state;
  // The commits on screen, their layout and row elements; rebuilt when the set changes.
  let view = { key: null, commits: [], rows: [], elements: new Map(), owned: null };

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

  function anchor(className, text, url) {
    if (!url || !url.startsWith("https://github.com/")) return el("span", className, text);
    const node = el("a", className, text);
    node.href = url;
    node.target = "_blank";
    node.rel = "noopener noreferrer";
    return node;
  }

  function paths(segments, extra) {
    const byColour = new Map();
    for (const segment of segments) {
      const d = segmentPath(segment, GAP, HEIGHT);
      byColour.set(segment.colour, (byColour.get(segment.colour) || "") + d);
    }
    return [...byColour].map(([colour, d]) => svgEl("path", { class: `c${colour}${extra}`, d }));
  }

  function graph(row) {
    const columns = Math.max(row.col, ...row.segments.flatMap((s) => [s.from, s.to])) + 1;
    const svg = svgEl("svg", { class: "graph", width: columns * GAP, height: HEIGHT });
    svg.append(...paths(row.segments, ""));
    const x = GAP / 2 + row.col * GAP;
    if (row.stub) {
      const d = `M${x} ${HEIGHT / 2}V${HEIGHT}`;
      svg.append(svgEl("path", { class: `c${row.colour} stub`, d }));
    }
    svg.append(svgEl("circle", { class: "node", cx: x, cy: HEIGHT / 2, r: 3.5 }));
    return svg;
  }

  function rowElement(commit, row) {
    const shown = rowView(commit, refs.get(commit.h));
    const line = el("div", "row");
    line.dataset.hash = commit.h;
    line.append(graph(row), el("span", "hash", shown.hash));
    if (commit.pr) line.append(anchor("pr", `#${commit.pr.n}`, commit.pr.url));
    const open = openHeads.get(commit.h);
    if (open) line.append(anchor("pr open", `#${open.n} open`, open.url));
    for (const ref of shown.refs) line.append(el("span", `ref ref-${ref.kind}`, ref.label));
    line.append(el("span", "subject", shown.subject));
    return line;
  }

  // The first commit on the trunk's first-parent chain that is on screen.
  function visibleTrunk(visible) {
    let at = trunkTip;
    while (at && !visible.has(at)) at = byHash.has(at) ? byHash.get(at).p[0] : null;
    return at;
  }

  function renderLog(set) {
    const commits = set ? data.commits.filter((c) => set.has(c.h)) : data.commits;
    const trunk = visibleTrunk(new Set(commits.map((c) => c.h)));
    const rows = layout(commits, trunk);
    const elements = new Map();
    const fragment = document.createDocumentFragment();
    commits.forEach((commit, i) => {
      const line = rowElement(commit, rows[i]);
      elements.set(commit.h, line);
      fragment.append(line);
    });
    if (!commits.length) fragment.append(el("div", "empty", "No commits in this view"));
    $("log").replaceChildren(fragment);
    view = { key: view.key, commits, rows, elements, trunk, owned: null };
  }

  function thickEdges() {
    if (!state.t) return new Set();
    if (!view.owned) {
      view.owned = owners(view.commits, view.trunk, threadTips(view.commits, data.refs));
    }
    const [child, parent = null] = state.t.split("..");
    return highlight(view.commits, view.owned, { child, parent }, state.all);
  }

  function renderThread() {
    document.querySelectorAll(".thick").forEach((node) => node.remove());
    const edges = thickEdges();
    if (!edges.size) return;
    view.commits.forEach((commit, i) => {
      const segments = view.rows[i].segments.filter((s) => s.edges.some((e) => edges.has(e)));
      if (!segments.length) return;
      const svg = view.elements.get(commit.h).firstElementChild;
      const node = svg.querySelector("circle");
      for (const path of paths(segments, " thick")) svg.insertBefore(path, node);
    });
  }

  function field(label, ...content) {
    const line = el("div", "field");
    line.append(el("div", "label", label), ...content);
    return line;
  }

  // A label and its value on one line.
  function inline(label, value) {
    const line = el("div", "field");
    line.append(el("span", "label", label), " ", value);
    return line;
  }

  function copyIcon() {
    const icon = svgEl("svg", { class: "icon", viewBox: "0 0 16 16", width: 13, height: 13 });
    icon.append(svgEl("path", { d: "M2.5 5.5h8v8h-8zM5.5 5.5v-3h8v8h-3" }));
    return icon;
  }

  function copyButton(text, what) {
    const button = el("button", "copy");
    button.type = "button";
    button.dataset.copy = text;
    button.dataset.tip = `copy ${what}`;
    button.setAttribute("aria-label", `copy ${what}`);
    button.append(copyIcon());
    return button;
  }

  async function copy(button) {
    let told = "copied";
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
    } catch {
      told = "copy failed";
    }
    button.dataset.tip = told;
    button.classList.add("told");
    clearTimeout(Number(button.dataset.timer));
    button.dataset.timer = setTimeout(() => {
      button.classList.remove("told");
      button.dataset.tip = button.getAttribute("aria-label");
    }, 1200);
  }

  function copyable(text, what, ...content) {
    const line = el("div", "item");
    line.append(...content, copyButton(text, what));
    return line;
  }

  function parentLine(parent) {
    const short = shortHash(parent.hash);
    const go = el("button", "parent", short);
    go.type = "button";
    go.dataset.hash = parent.hash;
    go.dataset.tip = "click to go to this parent";
    const line = copyable(short, "parent hash", go);
    if (parent.url) line.append(" ", anchor("link", "GitHub", parent.url));
    return line;
  }

  function heading(shown) {
    const title = el("span", "title", `#${shown.short}`);
    title.dataset.tip = shown.hash;
    return copyable(shown.short, "hash", title);
  }

  function renderPanel() {
    const panel = $("panel");
    const commit = view.elements.has(state.sel) ? byHash.get(state.sel) : null;
    panel.hidden = !commit;
    document.body.classList.toggle("with-panel", Boolean(commit));
    if (!commit) return;
    const shown = panelView(data, commit, byHash);
    const close = el("button", "close", "close (Esc)");
    close.type = "button";
    const parts = [close, heading(shown)];
    if (shown.notice) parts.push(el("div", "warning", shown.notice));
    if (shown.url) parts.push(anchor("link", "open commit on GitHub", shown.url));
    const pr = membership(data.commits, data.prs.items, trunkTip, commit.h);
    if (pr) parts.push(inline("pull request", anchor("link", `#${pr.n}`, pr.url)));
    else parts.push(inline("pull request:", "not a PR"));
    const { name, email } = shown.author;
    parts.push(
      field(
        "author",
        copyable(name, "author name", el("span", "", name)),
        copyable(email, "author email", el("span", "", email)),
      ),
    );
    if (shown.authored) parts.push(inline("authored", shown.authored));
    parts.push(inline("committed", shown.committed));
    if (shown.committer) {
      const { name: by, email: at } = shown.committer;
      parts.push(field("committer", el("div", "", by), el("div", "", at)));
    }
    if (shown.refs.length) {
      parts.push(field("refs", ...shown.refs.map((r) => anchor("item link", r.label, r.url))));
    }
    parts.push(field("message", el("pre", "", shown.message)));
    const parents = shown.parents.map(parentLine);
    const none = commit.shallow ? "cut off by the shallow clone" : "none (first commit)";
    parts.push(field("parents", ...(parents.length ? parents : [el("div", "", none)])));
    const files = shown.files.map((file) => {
      const line = el("div", "item");
      line.append(el("span", "status", file.status), anchor("path", file.path, file.url));
      return line;
    });
    if (shown.filesNote) files.push(el("div", "note", shown.filesNote));
    parts.push(field("files", ...files));
    panel.replaceChildren(...parts);
  }

  function renderControls(error) {
    const input = $("filter");
    if (document.activeElement !== input) input.value = state.f;
    const toggle = $("filter-toggle");
    toggle.disabled = !state.f;
    toggle.textContent = state.f && !state.off && !state.lol ? "filter: on" : "filter: off";
    toggle.setAttribute("aria-pressed", String(toggle.textContent === "filter: on"));
    $("lol-toggle").setAttribute("aria-pressed", String(state.lol));
    $("all-toggle").textContent = state.all ? "thread: all ancestors" : "thread: branch to fork";
    $("error").hidden = !error;
    $("error").textContent = error || "";
  }

  function render() {
    const { set, error } = viewState.shown(data, state);
    const key = JSON.stringify([state.lol, !state.lol && !state.off && !error ? state.f : ""]);
    if (key !== view.key) {
      renderLog(set);
      view.key = key;
    }
    renderControls(error);
    for (const marked of document.querySelectorAll(".row.selected, .row.marked")) {
      marked.classList.remove("selected", "marked");
    }
    const selected = view.elements.get(state.sel);
    if (selected) selected.classList.add("selected");
    const ref = data.refs.find((r) => r.name === state.ref);
    const target = ref && view.elements.get(ref.commit);
    if (target) target.classList.add("marked");
    renderThread();
    renderPanel();
  }

  // Brings a commit's row into view; a row already on screen is left where it is.
  function reveal(hash) {
    const line = view.elements.get(hash);
    if (!line) return;
    const top = document.querySelector("header").getBoundingClientRect().bottom;
    if (onScreen(line.getBoundingClientRect(), top, window.innerHeight)) return;
    line.scrollIntoView({ block: "center" });
  }

  // Chrome drops rapid replaceState calls, so scroll positions are saved sparingly.
  const saveScroll = () => history.replaceState({ scroll: window.scrollY }, "", location.hash || "#");

  function navigate(next, then) {
    const url = viewState.serialise(next, data.initial);
    const changed = url !== viewState.serialise(state, data.initial);
    if (changed) saveScroll();
    const rows = view.key;
    state = next;
    render();
    if (view.key !== rows) reveal(state.sel);
    if (then) then();
    if (changed) history.pushState({ scroll: window.scrollY }, "", url);
  }

  // `popped` is Back or Forward, which keep the scroll position they stored.
  function restore(popped) {
    state = viewState.parse(location.hash, data.initial);
    render();
    // Back and Forward replace what is being typed, even while the box has focus.
    $("filter").value = state.f;
    if (history.state) window.scrollTo(window.scrollX, history.state.scroll);
    if (history.state && popped) return;
    const ref = data.refs.find((r) => r.name === state.ref);
    reveal(state.sel || (!history.state && ref && ref.commit));
  }

  function onLogClick(event) {
    if (event.target.closest("a")) return;
    const line = event.target.closest(".row");
    if (!line) return;
    const hash = line.dataset.hash;
    const svg = event.target.closest("svg");
    if (svg) {
      const box = svg.getBoundingClientRect();
      const row = view.rows[view.commits.findIndex((c) => c.h === hash)];
      const x = event.clientX - box.left;
      const hit = hitTest(row, hash, x, event.clientY - box.top, GAP, HEIGHT);
      if (hit) {
        const t = hit.parent ? `${hit.child}..${hit.parent}` : hit.child;
        const clear = clearsThread(thickEdges(), hit, state.all, state.t, t);
        navigate({ ...state, t: clear ? "" : t });
        return;
      }
    }
    // Leave a text selection alone so that a subject can be copied.
    if (String(window.getSelection())) return;
    navigate({ ...state, sel: hash });
  }

  function onPanelClick(event) {
    const button = event.target.closest(".copy");
    if (button) copy(button);
    if (event.target.closest(".close")) navigate({ ...state, sel: "" });
    const parent = event.target.closest(".parent");
    if (!parent) return;
    const hash = parent.dataset.hash;
    if (!byHash.has(hash)) return;
    const next = { ...state, sel: hash };
    if (!view.elements.has(hash)) Object.assign(next, { off: true, lol: false });
    navigate(next, () => reveal(hash));
  }

  function fillJump() {
    const select = $("jump");
    select.append(new Option("jump to ...", ""));
    for (const [label, kind] of [["Branches", "branch"], ["Remote branches", "remote"], ["Tags", "tag"]]) {
      const group = el("optgroup");
      group.label = label;
      const items = data.refs.filter((r) => r.kind === kind && !r.alias_of);
      for (const ref of items) {
        group.append(new Option(ref.name.replace(/^refs\/(heads|remotes|tags)\//, ""), ref.name));
      }
      if (items.length) select.append(group);
    }
  }

  function renderStatus() {
    const shown = statusView(data);
    $("repo").textContent = shown.repo;
    $("generated").textContent = "generated " + shown.generated;
    for (const warning of shown.warnings) {
      $("warnings").append(el("span", "warning", "⚠ " + warning));
    }
    document.title = `${shown.repo} - git see ${shown.generated}`;
  }

  // The panel sits below the header, whose height depends on how it wraps.
  const header = document.querySelector("header");
  new ResizeObserver(() => {
    document.documentElement.style.setProperty("--header", `${header.offsetHeight}px`);
  }).observe(header);

  history.scrollRestoration = "manual";
  renderStatus();
  fillJump();
  restore(false);

  let timer;
  window.addEventListener("scroll", () => {
    clearTimeout(timer);
    timer = setTimeout(saveScroll, 200);
  });
  window.addEventListener("popstate", () => {
    clearTimeout(timer);
    restore(true);
  });
  $("log").addEventListener("click", onLogClick);
  $("panel").addEventListener("click", onPanelClick);
  $("controls").addEventListener("submit", (event) => event.preventDefault());
  $("filter").addEventListener("keydown", (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault();
    const next = viewState.applyFilter(state, event.target.value);
    const { error } = viewState.shown(data, next);
    if (error) renderControls(error);
    else navigate(next);
  });
  $("filter-toggle").addEventListener("click", () => navigate(viewState.toggleFilter(state)));
  $("lol-toggle").addEventListener("click", () => navigate(viewState.toggleLol(state)));
  $("all-toggle").addEventListener("click", () => navigate({ ...state, all: !state.all }));
  $("jump").addEventListener("change", (event) => {
    const name = event.target.value;
    // Back to the placeholder, so that the same ref can be chosen again.
    event.target.value = "";
    const ref = data.refs.find((r) => r.name === name);
    if (!ref) return;
    navigate(viewState.jump(data, state, name), () => reveal(ref.commit));
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && state.sel) navigate({ ...state, sel: "" });
  });
})();
