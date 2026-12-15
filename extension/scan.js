// Reads what is inside a selection box: text, fields, buttons and links, plus where the box sits on the page.
// Walks open and closed shadow roots, so web components are covered. Embedded frames are not.
(() => {
  if (globalThis.GlanceScan) return;

  const TEXT_CAP = 6000;
  const MAX_FIELDS = 40;
  const MAX_ITEMS = 60;
  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "HEAD"]);
  const NO_TEXT_PARENTS = new Set(["TEXTAREA", "SELECT", "OPTION"]);
  const SKIP_INPUT_TYPES = new Set(["hidden", "password", "file", "submit", "button", "reset", "image"]);
  const FIELD_ROLES = new Set(["textbox", "searchbox", "combobox", "checkbox", "switch", "radio", "spinbutton", "slider", "listbox"]);
  const TOGGLE_ROLES = new Set(["checkbox", "switch", "radio"]);
  const ITEM_ROLES = new Set(["button", "link", "tab", "menuitem", "menuitemcheckbox", "menuitemradio", "option", "treeitem"]);
  const CONTAINER_ROLES = {
    dialog: "dialog", alertdialog: "dialog", form: "form", main: "main", navigation: "navigation",
    complementary: "sidebar", banner: "header", contentinfo: "footer", region: "section", tabpanel: "tab panel",
    table: "table", grid: "table", list: "list", toolbar: "toolbar", menu: "menu", article: "article",
  };
  const CONTAINER_TAGS = {
    DIALOG: "dialog", FORM: "form", MAIN: "main", NAV: "navigation", ASIDE: "sidebar", HEADER: "header",
    FOOTER: "footer", TABLE: "table", SECTION: "section", ARTICLE: "article", FIELDSET: "group",
  };

  const clip = (s, n) => (s.length > n ? s.slice(0, n - 1) + "…" : s);
  const squash = (s) => (s || "").replace(/\s+/g, " ").trim();
  const shadowOf = (el) => {
    try {
      return globalThis.chrome?.dom?.openOrClosedShadowRoot?.(el) ?? el.shadowRoot ?? null;
    } catch {
      return el.shadowRoot ?? null;
    }
  };
  const roleOf = (el) => (el.getAttribute("role") || "").toLowerCase().split(/\s+/)[0];
  const textOf = (el) => squash(el?.innerText ?? el?.textContent ?? "");
  const inBox = (r, x, y) => x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h;

  // A field counts when most of it is in the box, or the box sits mostly inside it (a big editor like Gmail's body).
  function overlapsEnough(r, b) {
    if (!b.width || !b.height) return false;
    const w = Math.min(r.x + r.w, b.right) - Math.max(r.x, b.left);
    const h = Math.min(r.y + r.h, b.bottom) - Math.max(r.y, b.top);
    if (w <= 0 || h <= 0) return false;
    if (w * h >= 0.5 * Math.min(r.w * r.h, b.width * b.height)) return true;
    // A wide field cut by the box's side edge (Gmail's To and Subject rows): most of its height and a usable strip are inside.
    return h >= 0.6 * b.height && w >= Math.min(40, 0.5 * b.width);
  }

  function idText(el, attr) {
    const ids = el.getAttribute(attr);
    if (!ids) return "";
    const root = el.getRootNode();
    return ids
      .split(/\s+/)
      .map((id) => root.getElementById?.(id) || document.getElementById(id))
      .filter(Boolean)
      .map(textOf)
      .join(" ");
  }

  function fieldName(el) {
    let own = "";
    // Read in place: a cloned label re-parses any icon inside it, and a page's malformed SVG then logs as our error.
    if (el.labels?.[0]) {
      const w = document.createTreeWalker(el.labels[0], NodeFilter.SHOW_TEXT);
      for (let n; (n = w.nextNode()); ) if (!n.parentElement?.closest("input, select, textarea")) own += n.data;
    }
    return clip(
      squash(
        idText(el, "aria-labelledby") || el.getAttribute("aria-label") || squash(own) ||
        el.getAttribute("placeholder") || el.getAttribute("title") || el.getAttribute("name") || el.id || "",
      ) || "(unlabelled)",
      80,
    );
  }

  function itemName(el) {
    return clip(
      squash(idText(el, "aria-labelledby") || el.getAttribute("aria-label") || textOf(el) || el.getAttribute("title") ||
        el.getAttribute("alt") || el.getAttribute("value") || ""),
      80,
    );
  }

  function fieldInfo(el) {
    const tag = el.tagName;
    const role = roleOf(el);
    if (tag === "INPUT") {
      if (SKIP_INPUT_TYPES.has(el.type) || el.disabled || el.readOnly || /^cc-/.test(el.autocomplete || "")) return null;
      if (el.type === "checkbox" || el.type === "radio") return { kind: el.type, toggle: true, fill: true };
      return { kind: role === "combobox" ? "text field with suggestions" : `text field (${el.type})`, fill: true };
    }
    if (tag === "TEXTAREA") return el.disabled || el.readOnly ? null : { kind: "text area", fill: true };
    if (tag === "SELECT") return el.disabled ? null : { kind: "dropdown", fill: true };
    if (el.isContentEditable) {
      const parent = el.parentElement || el.getRootNode().host;
      return parent?.isContentEditable ? null : { kind: "rich text editor", fill: true, editor: true };
    }
    if (FIELD_ROLES.has(role)) {
      if (el.getAttribute("aria-disabled") === "true") return null;
      if (el.querySelector("input, textarea, select, [contenteditable]")) return null;
      if (TOGGLE_ROLES.has(role)) return { kind: role, toggle: true, aria: true, fill: true };
      return { kind: `custom ${role}`, fill: false };
    }
    return null;
  }

  function fieldState(f) {
    const el = f.el;
    if (f.info.aria) return `checked=${el.getAttribute("aria-checked") === "true"}`;
    if (f.info.toggle) return `checked=${el.checked}`;
    if (el.tagName === "SELECT") {
      const opts = [...el.options].slice(0, 30).map((o) => `${o.value}=${squash(o.text)}`).join(" | ");
      return `value="${el.value}" options: ${opts}`;
    }
    if (f.info.editor) return `content="${clip(squash(el.innerText), 200)}"`;
    if (typeof el.value === "string") return `value="${clip(el.value, 200)}"`;
    return `shows "${clip(el.getAttribute("aria-valuetext") || el.getAttribute("aria-valuenow") || textOf(el), 100)}"`;
  }

  function describeField(f) {
    const notes = [];
    if (f.info.editor) notes.push("text you give is inserted at the cursor, existing content stays");
    if (!f.info.fill) notes.push("cannot be filled automatically, the user must use it");
    return `- ${f.id}: ${f.info.kind} "${f.label}" ${fieldState(f)}${notes.length ? ` (${notes.join("; ")})` : ""}`;
  }

  function itemFor(el, b, r) {
    if (!inBox(r, b.x + b.width / 2, b.y + b.height / 2)) return null;
    const role = roleOf(el);
    let kind = null;
    let extra = "";
    if (el.tagName === "A" && el.hasAttribute("href") && !role) {
      kind = "link";
      try {
        const u = new URL(el.href, location.href);
        extra = ` -> ${u.origin === location.origin ? u.pathname : u.origin + u.pathname}`;
      } catch {}
    } else if (el.tagName === "BUTTON" || (el.tagName === "INPUT" && /^(submit|button|reset)$/.test(el.type))) kind = "button";
    else if (ITEM_ROLES.has(role)) kind = role;
    else if (el.tagName === "IMG" && el.alt) kind = "image";
    if (!kind) return null;
    const state = [];
    if (el.disabled || el.getAttribute("aria-disabled") === "true") state.push("disabled");
    if (el.getAttribute("aria-selected") === "true") state.push("selected");
    if (el.getAttribute("aria-pressed") === "true") state.push("pressed");
    if (el.hasAttribute("aria-expanded")) state.push(el.getAttribute("aria-expanded") === "true" ? "expanded" : "collapsed");
    return `- [${kind}] "${itemName(el)}"${extra}${state.length ? ` (${state.join(", ")})` : ""}`;
  }

  function headingLevel(el) {
    const m = /^H([1-6])$/.exec(el.tagName);
    if (m) return +m[1];
    if (roleOf(el) === "heading") return +(el.getAttribute("aria-level") || 2);
    return 0;
  }

  function containerPath(el) {
    const parts = [];
    while (el && parts.length < 6) {
      const kind = CONTAINER_ROLES[roleOf(el)] || CONTAINER_TAGS[el.tagName];
      const labelled = el.hasAttribute("aria-label") || el.hasAttribute("aria-labelledby");
      if (kind && (el.tagName !== "SECTION" || labelled)) {
        let name = squash(idText(el, "aria-labelledby") || el.getAttribute("aria-label") || "");
        if (!name && kind === "dialog") name = textOf(el.querySelector("h1, h2, h3, [role=heading]"));
        parts.unshift(name ? `${kind} "${clip(name, 60)}"` : kind);
      }
      el = el.parentElement || el.getRootNode()?.host || null;
    }
    return parts.join(" > ");
  }

  const HTML_CAP = 2048;
  const DROP_TAGS = "script, style, noscript, template";

  const GENERATED_CLASS = /\d{3,}|^(css|sc|jsx|svelte|emotion|tw)-|__[\w-]*\d|^_[\w-]{5,}$/;
  const GENERATED_ID = /\d{3,}|^[:\d]|^(radix|headlessui|react-aria|mui|ember)\b|[a-f0-9]{8}/i;
  const TEST_ATTRS = ["data-testid", "data-test", "data-cy", "data-qa"];

  const rootOf = (el) => el.getRootNode?.() || document;
  const unique = (el, sel) => {
    try {
      const all = rootOf(el).querySelectorAll(sel);
      return all.length === 1 && all[0] === el;
    } catch {
      return false;
    }
  };
  // A selector that survives restyling: a test id or a hand-written id.
  function anchorOf(el) {
    for (const a of TEST_ATTRS) {
      const v = el.getAttribute(a);
      if (v) return `[${a}="${CSS.escape(v)}"]`;
    }
    return el.id && !GENERATED_ID.test(el.id) ? `#${CSS.escape(el.id)}` : null;
  }

  function step(n) {
    let part = n.tagName.toLowerCase();
    const classes = [...n.classList].filter((c) => !GENERATED_CLASS.test(c)).slice(0, 2);
    if (classes.length) part += classes.map((c) => "." + CSS.escape(c)).join("");
    const parent = n.parentElement;
    if (parent) {
      const same = [...parent.children].filter((c) => c.tagName === n.tagName);
      if (same.length > 1) part += `:nth-of-type(${same.indexOf(n) + 1})`;
    }
    return part;
  }

  // The element's own anchor when unique; else the nearest anchored ancestor plus a short path; else at most 4 levels.
  function stableSelector(el) {
    const own = anchorOf(el);
    if (own && unique(el, own)) return own;
    const parts = [step(el)];
    if (unique(el, parts[0])) return parts[0];
    for (let n = el.parentElement; n && parts.length < 4; n = n.parentElement) {
      const a = anchorOf(n);
      if (a && unique(n, a)) {
        const sel = [a, ...parts].join(" > ");
        if (unique(el, sel)) return sel;
      }
      parts.unshift(step(n));
    }
    const sel = parts.join(" > ");
    const host = rootOf(el).host;
    // ">>>" marks a step into a web component's shadow root.
    return host ? `${host.tagName.toLowerCase()} >>> ${sel}` : sel;
  }

  function styleSummary(el) {
    const s = getComputedStyle(el);
    const b = el.getBoundingClientRect();
    const bg = /^rgba\(.*,\s*0\)$|^transparent$/.test(s.backgroundColor) ? "" : `; background ${s.backgroundColor}`;
    return `display ${s.display}; ${Math.round(b.width)}x${Math.round(b.height)}; color ${s.color}${bg}; font ${s.fontWeight} ${s.fontSize} ${s.fontFamily.split(",")[0].replace(/["']/g, "")}`;
  }

  // The element under the point, skipping Glance's own layer and stepping into shadow roots.
  function elementAt(x, y, exclude) {
    let el = document.elementsFromPoint(x, y).find((e) => e !== exclude);
    for (let i = 0; el && i < 20; i++) {
      const inner = shadowOf(el)?.elementFromPoint?.(x, y);
      if (!inner || inner === el) break;
      el = inner;
    }
    return el && el !== document.documentElement && el !== document.body ? el : null;
  }

  const KIND = { INPUT: "field", SELECT: "dropdown", TEXTAREA: "text box", BUTTON: "button", A: "link", IMG: "image" };
  const GROUP = { TABLE: "Table", FORM: "Form", NAV: "Navigation", UL: "List", OL: "List" };

  // What a person would call the element: "Email field", "Plan dropdown", "Save settings button", or its own words.
  function plainName(el) {
    let kind = KIND[el.tagName] || (fieldInfo(el) ? "field" : "");
    if (el.type === "checkbox" || el.type === "radio") kind = el.type === "radio" ? "option" : "checkbox";
    if (kind) return `${clip(/^(button|link|image)$/.test(kind) ? itemName(el) : fieldName(el), 40)} ${kind}`.trim();
    const label = squash(idText(el, "aria-labelledby") || el.getAttribute("aria-label") || textOf(el.querySelector("h1, h2, h3, h4, legend, caption, [role=heading]")));
    return clip(label || GROUP[el.tagName] || textOf(el), 40) || "Area";
  }

  // For a dragged box, the smallest element that holds most of it; for a pick, the element itself.
  function subjectOf(el, r) {
    for (let n = el; n && n !== document.body; n = n.parentElement) {
      const b = n.getBoundingClientRect();
      const w = Math.min(r.x + r.w, b.right) - Math.max(r.x, b.left);
      const h = Math.min(r.y + r.h, b.bottom) - Math.max(r.y, b.top);
      if (w > 0 && h > 0 && w * h >= 0.6 * r.w * r.h) return n;
    }
    return el;
  }

  const SVG_NS = "http://www.w3.org/2000/svg";
  const SVG_SAFE_ATTR = /^(id|class|role|aria-[\w-]+|data-[\w-]+)$/i;

  // Built by hand in an inert document rather than cloned: cloning re-parses SVG geometry, and a page's own malformed
  // path then logs as a Glance error; the inert document also keeps shortened src values from fetching anything.
  // SVG keeps only its shell (icon geometry means nothing in a note).
  function inertCopy(node, doc) {
    const svg = node.namespaceURI === SVG_NS;
    const out = doc.createElementNS(node.namespaceURI || "http://www.w3.org/1999/xhtml", node.localName);
    for (const a of node.attributes) {
      if (/^on/i.test(a.name) || (svg && !SVG_SAFE_ATTR.test(a.name))) continue;
      try {
        out.setAttribute(a.name, a.value.length > 200 ? a.value.slice(0, 60) + "..." : a.value);
      } catch {} // Names the HTML parser accepts but setAttribute rejects, like Vue's @click.
    }
    if (svg) return out;
    for (const c of node.childNodes) {
      if (c.nodeType === Node.TEXT_NODE) out.appendChild(doc.createTextNode(c.data));
      else if (c.nodeType === Node.ELEMENT_NODE && !c.matches(DROP_TAGS)) out.appendChild(inertCopy(c, doc));
    }
    return out;
  }

  // The chosen element (or the one under the box center), for a coding session to find it in source.
  function centerElement(r, target, exclude) {
    const el = target || elementAt(r.x + r.w / 2, r.y + r.h / 2, exclude);
    if (!el || el === document.documentElement || el === document.body) return null;
    const html = inertCopy(el, document.implementation.createHTMLDocument("")).outerHTML.replace(/\n\s*\n/g, "\n");
    return {
      el,
      name: plainName(el),
      selector: stableSelector(el),
      styles: styleSummary(el),
      html: html.length > HTML_CAP ? html.slice(0, HTML_CAP - 1) + "…" : html,
    };
  }

  // Text the user highlighted on the page, when it overlaps the selection.
  // The range is saved when the mouse goes down, before a click can clear the selection.
  function savedSelection() {
    const sel = document.getSelection();
    return sel && !sel.isCollapsed && sel.rangeCount ? { text: sel.toString(), range: sel.getRangeAt(0).cloneRange() } : null;
  }

  function selectedText(r, saved) {
    const text = saved?.text.trim();
    if (!text) return "";
    const hit = [...saved.range.getClientRects()].some((q) => q.right > r.x && q.left < r.x + r.w && q.bottom > r.y && q.top < r.y + r.h);
    return hit ? clip(text, 2000) : "";
  }

  function scan(r, exclude, target, saved) {
    const fragments = [];
    const fields = [];
    const items = [];
    const headings = [];
    let hasTable = false;
    const range = document.createRange();
    let textLen = 0;

    const visit = (root) => {
      for (let c = root.firstChild; c; c = c.nextSibling) {
        if (c.nodeType === Node.TEXT_NODE) {
          if (textLen > TEXT_CAP || !c.nodeValue.trim() || NO_TEXT_PARENTS.has(c.parentElement?.tagName)) continue;
          range.selectNodeContents(c);
          const rect = [...range.getClientRects()].find((q) => inBox(r, q.x + q.width / 2, q.y + q.height / 2));
          if (!rect) continue;
          const text = squash(c.nodeValue);
          fragments.push({ text, top: rect.top, bottom: rect.bottom });
          textLen += text.length + 1;
          continue;
        }
        if (c.nodeType !== Node.ELEMENT_NODE || c === exclude || SKIP_TAGS.has(c.tagName)) continue;
        const b = c.getBoundingClientRect();
        if (!b.width && !b.height && getComputedStyle(c).display === "none") continue;

        if (!hasTable && (c.tagName === "TABLE" || /^(table|grid)$/.test(roleOf(c))) && overlapsEnough(r, b)) hasTable = true;

        const level = headingLevel(c);
        if (level && b.width) headings.push({ level, text: clip(textOf(c), 100), top: b.top, bottom: b.bottom });

        const info = fields.length < MAX_FIELDS && overlapsEnough(r, b) ? fieldInfo(c) : null;
        if (info) fields.push({ id: "f" + (fields.length + 1), el: c, info, label: fieldName(c), rect: b });
        else if (items.length < MAX_ITEMS) {
          const item = itemFor(c, b, r);
          if (item) items.push(item);
        }

        const sr = shadowOf(c);
        if (sr) visit(sr);
        visit(c);
      }
    };
    visit(document.body || document.documentElement);

    let text = "";
    let lastBottom = null;
    for (const f of fragments) {
      if (lastBottom !== null) text += f.top > lastBottom - 2 ? "\n" : " ";
      text += f.text;
      lastBottom = f.bottom;
    }

    const center = centerElement(r, target, exclude);
    const above = headings.filter((hd) => hd.bottom <= r.y + 4).sort((a, b) => b.bottom - a.bottom)[0];
    return {
      text: clip(text, TEXT_CAP),
      fields,
      items,
      hasTable,
      page: {
        title: document.title,
        address: location.origin + location.pathname,
        description: clip(squash(document.querySelector("meta[name='description']")?.content || ""), 200),
        headings: headings.filter((hd) => hd.level <= 2 && hd.text).slice(0, 12).map((hd) => `H${hd.level} "${hd.text}"`),
        nearestHeadingAbove: above ? `H${above.level} "${above.text}"` : "",
        nearestHeadingText: above?.text || "",
        container: containerPath(center?.el || elementAt(r.x + r.w / 2, r.y + r.h / 2, exclude)),
      },
      center,
      label: center ? plainName(target || subjectOf(center.el, r)) : "Area",
      selection: selectedText(r, saved),
    };
  }

  globalThis.GlanceScan = { scan, describeField, elementAt, plainName, savedSelection };
})();
