"use strict";
// `git lolf` matching in the browser. Mirrors git_see/filters.py; both run
// tests/fixtures/filter_cases.json.
(function (root) {
  const UNSUPPORTED = /\.\.|@\{|\^\{|^:|\[\[[:=.]/;
  const SUFFIX = /^(.*?)((?:[~^][0-9]*)*)$/;

  // A shell `case` pattern, where * also matches "/".
  function glob(pattern) {
    const literal = (c) => c.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    let out = "";
    for (let i = 0; i < pattern.length; i++) {
      const char = pattern[i];
      const end = char === "[" ? pattern.indexOf("]", i + 2) : -1;
      if (char === "*") out += ".*";
      else if (char === "?") out += ".";
      else if (end !== -1) {
        let body = pattern.slice(i + 1, end);
        const negate = body[0] === "!" || body[0] === "^";
        if (negate) body = body.slice(1);
        if (!body) return /(?!)/; // "[!]" matches nothing in the shell
        out += `[${negate ? "^" : ""}${body.replace(/[\\[]/g, "\\$&")}]`;
        i = end;
      } else if (char === "\\" && i + 1 < pattern.length) out += literal(pattern[++i]);
      else out += literal(char);
    }
    try {
      return new RegExp(`^${out}$`, "s");
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
      return /(?!)/; // e.g. a reversed range; the shell matches nothing with it
    }
  }

  function parentMap(data) {
    return new Map(data.commits.map((c) => [c.h, c.p]));
  }

  function walk(parents, tips) {
    const seen = new Set();
    const queue = [...tips];
    while (queue.length) {
      const commit = queue.pop();
      if (seen.has(commit) || !parents.has(commit)) continue;
      seen.add(commit);
      queue.push(...parents.get(commit));
    }
    return seen;
  }

  const ancestors = (data, tips) => walk(parentMap(data), tips);

  function index(data) {
    const parents = parentMap(data);
    const refs = new Map(data.refs.map((r) => [r.name, r.commit]));
    const locals = [];
    const origin = [];
    for (const [name, commit] of refs) {
      if (name.startsWith("refs/heads/")) locals.push([name.slice(11), commit]);
      else if (name.startsWith("refs/remotes/origin/") && name !== "refs/remotes/origin/HEAD") {
        origin.push([name.slice(13), commit]);
      }
    }

    function named(base) {
      if (base === "HEAD" || base === "@") return data.head.commit;
      const candidates = base.startsWith("refs/") ? [base] : [];
      candidates.push(`refs/${base}`, `refs/tags/${base}`, `refs/heads/${base}`);
      candidates.push(`refs/remotes/${base}`, `refs/remotes/${base}/HEAD`);
      const found = candidates.find((name) => refs.has(name));
      if (found) return refs.get(found);
      if (!/^[0-9a-f]{4,40}$/.test(base)) return null;
      const matches = [...parents.keys()].filter((h) => h.startsWith(base));
      return matches.length === 1 ? matches[0] : null;
    }

    function revision(text) {
      const parts = SUFFIX.exec(text);
      if (!parts) return null;
      let commit = named(parts[1]);
      for (const [, operator, digits] of parts[2].matchAll(/([~^])([0-9]*)/g)) {
        const count = digits ? Number(digits) : 1;
        const steps = operator === "~" ? count : Math.min(count, 1);
        const parent = operator === "~" ? 0 : count - 1;
        for (let n = 0; n < steps; n++) {
          const above = parents.get(commit) || [];
          if (parent >= above.length) return null;
          commit = above[parent];
        }
      }
      return commit || null;
    }

    function pick(rev, pattern, pools) {
      const commit = revision(rev);
      if (commit) return [commit];
      const matcher = glob(pattern);
      return pools.flat().filter(([name]) => matcher.test(name)).map(([, c]) => c);
    }

    function tips(arg) {
      if (arg.startsWith("origin/")) return pick(arg, arg, [locals, origin]);
      if (arg === "HEAD" || /^HEAD[~^:@]/.test(arg)) return pick(arg, arg, [locals]);
      const remote = pick(`refs/remotes/origin/${arg}`, `origin/${arg}`, [origin]);
      return remote.concat(pick(arg, arg, [locals]));
    }

    return { parents, tips };
  }

  // {set} of commit hashes `git lolf <args>` would show, or {error}.
  function select(data, args) {
    const { parents, tips } = index(data);
    const include = [];
    const exclude = [];
    for (const arg of args) {
      const negated = arg.startsWith("^");
      const body = negated ? arg.slice(1) : arg;
      if (UNSUPPORTED.test(body)) return { error: `revision syntax not supported: ${arg}` };
      const found = tips(body);
      if (!found.length) return { error: `no branch/ref matches: ${arg}` };
      (negated ? exclude : include).push(...found);
    }
    const hidden = walk(parents, exclude);
    return { set: new Set([...walk(parents, include)].filter((h) => !hidden.has(h))) };
  }

  const api = { select, ancestors };
  if (typeof module !== "undefined") module.exports = api;
  else Object.assign(root, api);
})(this);
