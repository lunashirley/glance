const HOST = "com.luna.glance";
const VERSION = chrome.runtime.getManifest().version;
const IS_MAC = /Mac/i.test(navigator.userAgentData?.platform || navigator.platform);
const RUN_INSTALLER = IS_MAC
  ? "In Terminal, run bash install.sh from the Glance download, then check again."
  : "Run Install Glance from the unzipped Glance download, then check again.";
const CLAUDE_URL = "https://code.claude.com/docs/en/setup";

const $ = (id) => document.getElementById(id);
let pendingEnable = null;

function ask(msg, ms) {
  return Promise.race([
    chrome.runtime.sendNativeMessage(HOST, msg),
    new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), ms)),
  ]);
}

function setCheck(id, state, detail, fix = "") {
  const li = $(id);
  li.dataset.state = state;
  li.querySelector(".detail").textContent = detail;
  const f = li.querySelector(".fix");
  f.textContent = "";
  if (fix instanceof Node) f.appendChild(fix);
  else f.textContent = fix;
}

function withLink(before, href, label, after = "") {
  const span = document.createElement("span");
  const a = document.createElement("a");
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener";
  a.textContent = label;
  span.append(before, a, after);
  return span;
}

function helperError(message) {
  if (/not found/i.test(message)) return ["Not installed yet.", RUN_INSTALLER];
  if (/forbidden/i.test(message)) return ["Installed for a different copy of the extension.", RUN_INSTALLER];
  if (/exited/i.test(message)) return ["It wouldn't start. Usually Python moved or was removed.", RUN_INSTALLER];
  if (message === "timeout") return ["No answer. It may be from an older Glance.", RUN_INSTALLER];
  return [message, RUN_INSTALLER];
}

const plan = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "");

async function runChecks() {
  setCheck("c-helper", "wait", "Looking for it...");
  setCheck("c-claude", "wait", "Looking for it...");
  $("session-switch").disabled = true;
  $("ready").hidden = true;
  let d;
  try {
    d = await ask({ type: "doctor" }, 20000);
  } catch (e) {
    const [detail, fix] = helperError(String(e.message || e));
    setCheck("c-helper", "bad", detail, fix);
    setCheck("c-claude", "idle", "Waiting on the helper.");
    $("test").disabled = true;
    colophon(null);
    return;
  }
  if (d.version !== VERSION) {
    setCheck("c-helper", "warn", `Helper ${d.version}, extension ${VERSION}. They came from different downloads.`, RUN_INSTALLER);
  } else {
    setCheck("c-helper", "ok", `Installed and listening, on Python ${d.pythonVersion}.`);
  }
  colophon(d);

  if (!d.claude) {
    setCheck("c-claude", "bad", "Not found on this computer.",
      withLink("", CLAUDE_URL, "Install Claude Code", ", sign in, then run the Glance installer again."));
  } else if (!d.claudeVersion) {
    setCheck("c-claude", "bad", `Found, but it wouldn't start: ${d.claudeError || "no answer"}`,
      withLink("", CLAUDE_URL, "Reinstall Claude Code", ", then run the Glance installer again."));
  } else if (d.auth && !d.auth.loggedIn) {
    setCheck("c-claude", "warn", `Version ${d.claudeVersion}, but not signed in.`,
      "Open a terminal, run claude and sign in. Then check again.");
  } else {
    const how = d.auth?.authMethod === "claude.ai"
      ? (d.auth.subscriptionType ? `signed in on your ${plan(d.auth.subscriptionType)} plan` : "signed in with your Claude account")
      : `signed in${d.auth?.authMethod ? ` (${d.auth.authMethod})` : ""}`;
    setCheck("c-claude", "ok", `Version ${d.claudeVersion}, ${how}.`);
    $("ready").hidden = d.version !== VERSION;
  }
  $("test").disabled = !d.claude;
  if (d.claude) loadSession();
}

function colophon(d) {
  const dl = $("colophon");
  dl.textContent = "";
  const rows = d
    ? [["Helper", d.folder], ["Settings", `${d.config}, model ${d.model} (haiku is lighter on usage, opus is sharper and heavier)`], ["Log", d.log]]
    : [["Extension", VERSION]];
  for (const [k, v] of rows) {
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = k;
    dd.textContent = v;
    dl.append(dt, dd);
  }
}

async function testClaude() {
  const btn = $("test");
  btn.disabled = true;
  setCheck("c-test", "wait", "Knocking...");
  try {
    const r = await ask({ type: "test" }, 150000);
    if (r.ok) {
      const via = r.auth === "none" ? "on your subscription" : `using ${r.auth}`;
      setCheck("c-test", "ok", `Claude said “${r.reply}” in ${r.seconds} s, ${via}.`);
    } else {
      setCheck("c-test", "bad", `No answer: ${r.error}`, testFix(r.error || ""));
    }
  } catch (e) {
    const [detail, fix] = helperError(String(e.message || e));
    setCheck("c-test", "bad", detail, fix);
  } finally {
    btn.disabled = false;
  }
}

function testFix(error) {
  if (/log ?in|sign ?in|auth|credential|401|403/i.test(error)) return "Open a terminal, run claude and sign in. Then try again.";
  if (/limit|quota|429/i.test(error)) return "Your plan's usage limit is reached for now. Try again later.";
  return "Run claude in a terminal to see what it says, then try again.";
}

async function loadSession() {
  const sw = $("session-switch");
  const note = $("session-note");
  try {
    const s = await ask({ type: "session", action: "status" }, 30000);
    if (!s.ok) throw new Error(s.error);
    sw.setAttribute("aria-checked", String(s.state === "on"));
    sw.disabled = false;
    note.textContent = s.state === "outdated"
      ? "Found an older Glance setup in your Claude Code config. Switch on to point it here."
      : s.state === "on" ? "On. Sessions you start from now on can read your notes." : "";
  } catch (e) {
    note.textContent = `Couldn't read your Claude Code config: ${e.message || e}`;
  }
}

async function showPlan() {
  const enable = $("session-switch").getAttribute("aria-checked") !== "true";
  $("session-switch").disabled = true;
  try {
    const r = await ask({ type: "session", action: "plan", enable }, 30000);
    if (!r.ok) throw new Error(r.error);
    pendingEnable = enable;
    $("plan-title").textContent = enable ? "Here's exactly what changes:" : "Switching off removes it again:";
    $("plan-lines").textContent = r.lines.join("\n");
    $("session-plan").hidden = false;
    $("apply").focus();
  } catch (e) {
    $("session-note").textContent = `Couldn't prepare the change: ${e.message || e}`;
    $("session-switch").disabled = false;
  }
}

async function applyPlan() {
  $("apply").disabled = true;
  try {
    const s = await ask({ type: "session", action: "apply", enable: pendingEnable }, 60000);
    if (!s.ok) throw new Error(s.error);
    $("session-switch").setAttribute("aria-checked", String(s.state === "on"));
    $("session-note").textContent = s.state === "on"
      ? "Done. Restart any open Claude Code sessions to pick it up."
      : "Off. Notes you already sent stay in each project's .glance folder.";
  } catch (e) {
    $("session-note").textContent = `That didn't work: ${e.message || e}`;
  } finally {
    closePlan();
    $("apply").disabled = false;
  }
}

function closePlan() {
  $("session-plan").hidden = true;
  $("session-switch").disabled = false;
  $("session-switch").focus();
  pendingEnable = null;
}

async function showShortcut() {
  const cmd = (await chrome.commands.getAll()).find((c) => c.name === "glance-arm");
  const el = $("shortcut");
  el.textContent = "";
  if (cmd?.shortcut) {
    const k = document.createElement("kbd");
    k.textContent = cmd.shortcut;
    el.append(" (or press ", k, ")");
  }
}

$("version").textContent = `v${VERSION}`;
$("recheck").addEventListener("click", runChecks);
$("test").addEventListener("click", testClaude);
$("session-switch").addEventListener("click", showPlan);
$("apply").addEventListener("click", applyPlan);
$("cancel").addEventListener("click", closePlan);
document.addEventListener("keydown", (e) => e.key === "Escape" && !$("session-plan").hidden && closePlan());
showShortcut();
runChecks();
