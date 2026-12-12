// Code-level hints for the selected element on development builds: component name and source file.
// glanceProbe runs in the page's own world (React and Vue keep their data on DOM node properties the isolated
// content script can't see) and returns plain data; GlanceCode, in the content script, treats it as untrusted.
(() => {
  if (globalThis.GlanceCode) return;

  // Runs in the page's main world through chrome.scripting.executeScript, so it must stay self-contained.
  function glanceProbe(x, y) {
    const el = document.elementsFromPoint(x, y).find((e) => e.tagName !== "GLANCE-ROOT");
    const up = (n) => n.parentElement || n.getRootNode?.()?.host || null;
    const nameOf = (t) => (typeof t === "function" ? t.displayName || t.name : t && (t.displayName || nameOf(t.render) || nameOf(t.type))) || "";
    for (let n = el, d = 0; n && d < 30; n = up(n), d++) {
      const key = Object.keys(n).find((k) => k.startsWith("__reactFiber$") || k.startsWith("__reactInternalInstance$"));
      if (key) {
        const fiber = n[key];
        const chain = [];
        for (let o = fiber._debugOwner, i = 0; o && i < 8; o = o._debugOwner || o.owner, i++) chain.push(o.name || nameOf(o.type));
        const src = fiber._debugSource;
        if (src?.fileName) return { framework: "React", chain, file: src.fileName, line: src.lineNumber };
        // React 19 dropped _debugSource; the debug stack's first app frame names the served file (its line is not the source line).
        let stack = "";
        try {
          stack = String(fiber._debugStack?.stack || "");
        } catch {}
        const frame = stack.split("\n").slice(1).map((l) => /(https?:\/\/[^\s()]+?):\d+:\d+\)?\s*$/.exec(l)?.[1])
          .find((u) => u && !/node_modules|\/\.vite\/deps\/|\/@react-refresh|\/_next\/static\//.test(u));
        return { framework: "React", chain, file: frame ? new URL(frame).pathname.replace(/^\//, "") : "" };
      }
      if (n.__vueParentComponent) {
        const chain = [];
        let file = "";
        for (let c = n.__vueParentComponent, i = 0; c && i < 8; c = c.parent, i++) {
          chain.push(c.type?.__name || c.type?.name || "");
          file ||= c.type?.__file || "";
        }
        return { framework: "Vue", chain, file };
      }
    }
    return null;
  }

  // ---------- content-script side ----------
  const PROBE_WAIT_MS = 1500;
  const clean = (v, n) => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f]+/g, " ").trim().slice(0, n) : "");
  const NAME_RE = /^[\w$.\-]{3,80}$/;

  // Plain data from the page becomes {framework, chain, component, file, line}, or null on production builds.
  async function probe(x, y, el) {
    let r = null;
    try {
      r = (await Promise.race([chrome.runtime.sendMessage({ type: "probe", x, y }), new Promise((res) => setTimeout(res, PROBE_WAIT_MS))]))?.result;
    } catch {}
    // vite-plugin-vue-inspector writes "file:line:column" into the DOM.
    const insp = /^(.+?):(\d+)/.exec(el?.closest?.("[data-v-inspector]")?.getAttribute("data-v-inspector") || "");
    if (insp && (!r || !r.line)) r = { ...(r || { framework: "Vue", chain: [] }), file: insp[1], line: +insp[2] };
    if (!r || typeof r !== "object") return null;
    // Mangled names (one or two letters) mean a production bundle: nothing worth saying.
    const chain = (Array.isArray(r.chain) ? r.chain : []).map((s) => clean(s, 80)).filter((s) => NAME_RE.test(s)).slice(0, 8);
    const line = Number.isInteger(r.line) && r.line > 0 ? r.line : null;
    const out = { framework: clean(r.framework, 10), chain, component: chain[0] || "", file: clean(r.file, 300), line };
    return out.file || out.component ? out : null;
  }

  // One line for chat and notes: "SaveButton (in App), src/SaveButton.jsx:3 [React]".
  function describe(c) {
    if (!c) return "";
    const parents = c.chain.slice(1, 5).reverse().join(" > ");
    const who = c.component ? c.component + (parents ? ` (in ${parents})` : "") : "";
    const where = c.file ? c.file + (c.line ? `:${c.line}` : "") : "";
    return [who, where].filter(Boolean).join(", ") + (c.framework ? ` [${c.framework}]` : "");
  }

  globalThis.GlanceCode = { glanceProbe, probe, describe };
})();
