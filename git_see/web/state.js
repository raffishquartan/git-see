"use strict";
// The view as data: parsed from and written to the URL hash, and what it shows.
(function (root) {
  const filtering =
    typeof module !== "undefined" ? require("./filter.js") : { select: root.select, ancestors: root.ancestors };

  function parse(hash, defaults) {
    const query = new URLSearchParams(hash.replace(/^#/, ""));
    const flag = (key, fallback) => (query.has(key) ? query.get(key) === "1" : fallback);
    return {
      f: query.has("f") ? query.get("f") : defaults.filter,
      off: flag("off", false),
      lol: flag("lol", defaults.lol),
      ref: query.get("ref") || "",
      sel: query.get("sel") || "",
      t: query.get("t") || "",
      all: flag("all", false),
    };
  }

  function serialise(state, defaults) {
    const query = new URLSearchParams();
    if (state.f !== defaults.filter) query.set("f", state.f);
    if (state.off) query.set("off", "1");
    if (state.lol !== defaults.lol) query.set("lol", state.lol ? "1" : "0");
    for (const key of ["ref", "sel", "t"]) if (state[key]) query.set(key, state[key]);
    if (state.all) query.set("all", "1");
    return "#" + query.toString();
  }

  const words = (text) => text.split(/\s+/).filter(Boolean);

  const applyFilter = (state, text) => ({ ...state, f: words(text).join(" "), off: false, lol: false });

  function toggleFilter(state) {
    if (state.lol) return { ...state, lol: false, off: false };
    return { ...state, off: !state.off };
  }

  const toggleLol = (state) => ({ ...state, lol: !state.lol });

  // {set: null} means everything; an unusable filter also shows everything, with its error.
  function shown(data, state) {
    if (state.lol) {
      const head = data.head.commit ? [data.head.commit] : [];
      return { set: filtering.ancestors(data, head) };
    }
    const args = words(state.f);
    if (state.off || !args.length) return { set: null };
    const result = filtering.select(data, args);
    return result.error ? { set: null, error: result.error } : result;
  }

  function jump(data, state, name) {
    const ref = data.refs.find((r) => r.name === name);
    if (!ref) return state;
    const { set } = shown(data, state);
    const next = { ...state, ref: name, sel: ref.commit };
    if (!set || set.has(ref.commit)) return next;
    return { ...next, off: true, lol: false };
  }

  const api = { parse, serialise, applyFilter, toggleFilter, toggleLol, shown, jump };
  if (typeof module !== "undefined") module.exports = api;
  else root.viewState = api;
})(this);
