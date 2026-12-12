// The harness loads code.js with a script tag instead.
if (typeof importScripts === "function") importScripts("code.js");

const HOST = "com.luna.glance";
const MAX_IMAGE_SIDE = 1568;
const SETUP = "Open Glance setup to fix it: right-click the Glance toolbar button, then Options.";

const FRIENDLY_ERRORS = {
  "Specified native messaging host not found.": "The Glance helper isn't installed. " + SETUP,
  "Access to the specified native messaging host is forbidden.":
    "The Glance helper is set up for a different copy of the extension. " + SETUP,
  "Native host has exited.": "The Glance helper stopped. " + SETUP,
};

function friendly(message) {
  const text = FRIENDLY_ERRORS[message];
  if (text) openSetupOnce();
  return text || message;
}

// A broken install shows the setup page once per browser session, so the fix is one look away.
let setupOpening = false;
async function openSetupOnce() {
  if (setupOpening) return;
  setupOpening = true;
  const { setupShown } = await chrome.storage.session.get("setupShown");
  if (setupShown) return;
  await chrome.storage.session.set({ setupShown: true });
  chrome.runtime.openOptionsPage();
}

chrome.runtime.onInstalled.addListener(({ reason }) => {
  if (reason === "install") chrome.tabs.create({ url: "welcome.html" });
});

chrome.action.onClicked.addListener(arm);
chrome.commands.onCommand.addListener((command, tab) => command === "glance-arm" && arm(tab));

async function arm(tab) {
  if (!tab?.id) return;
  try {
    await chrome.tabs.sendMessage(tab.id, { type: "glance-arm" });
  } catch {
    const blocked = !/^(https?|file):/.test(tab.url || "");
    notice(tab.id, blocked
      ? "Glance can't run on this page: browser pages and the Web Store block extensions."
      : "Reload this tab to use Glance here (it was open before Glance was installed or updated).");
  }
}

function notice(tabId, title) {
  chrome.action.setBadgeBackgroundColor({ tabId, color: "#4A0404" });
  chrome.action.setBadgeText({ tabId, text: "!" });
  chrome.action.setTitle({ tabId, title });
  setTimeout(() => {
    chrome.action.setBadgeText({ tabId, text: "" }).catch(() => {});
    chrome.action.setTitle({ tabId, title: chrome.runtime.getManifest().action.default_title }).catch(() => {});
  }, 6000);
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "capture") {
    capture(sender.tab, msg).then(sendResponse, (e) => sendResponse({ error: String(e.message || e) }));
    return true;
  }
  if (msg.type === "pinshot") {
    pageShot(sender.tab, msg).then(sendResponse, (e) => sendResponse({ error: String(e.message || e) }));
    return true;
  }
  // Framework data lives on DOM node properties only the page's own world can read; the result is plain data.
  if (msg.type === "probe") {
    chrome.scripting.executeScript({
      target: { tabId: sender.tab.id, frameIds: [sender.frameId || 0] },
      world: "MAIN",
      func: GlanceCode.glanceProbe,
      args: [msg.x, msg.y],
    }).then(([r] = []) => sendResponse({ result: r?.result ?? null }), () => sendResponse({ result: null }));
    return true;
  }
  if (msg.type === "native" && ["projects", "send"].includes(msg.msg?.type)) {
    // One-shot: Chrome starts the helper, takes its first reply and stops it, so no Claude process is involved.
    chrome.runtime.sendNativeMessage(HOST, msg.msg).then(
      (reply) => sendResponse(reply || { ok: false, error: "The helper gave no answer." }),
      (e) => sendResponse({ ok: false, error: friendly(String(e.message || e)) }),
    );
    return true;
  }
});

const PAGE_IMAGE_WIDTH = 1024;
const MARK_COLOR = "#E0245E";

// Returns the box with each field outlined and labelled (f1, f2...), plus a small shot of the whole
// viewport with the box outlined, so Claude can tie the field list to pixels and see the surroundings.
async function capture(tab, { rect, viewportWidth, marks = [] }) {
  const dataUrl = await chrome.tabs.captureVisibleTab(tab.windowId, { format: "png" });
  const bitmap = await createImageBitmap(await (await fetch(dataUrl)).blob());
  const k = bitmap.width / viewportWidth;
  const sx = Math.max(0, Math.round(rect.x * k));
  const sy = Math.max(0, Math.round(rect.y * k));
  const sw = Math.min(bitmap.width - sx, Math.round(rect.w * k));
  const sh = Math.min(bitmap.height - sy, Math.round(rect.h * k));
  const scale = Math.min(1, MAX_IMAGE_SIDE / Math.max(sw, sh));
  const box = new OffscreenCanvas(Math.max(1, Math.round(sw * scale)), Math.max(1, Math.round(sh * scale)));
  const g = box.getContext("2d");
  g.drawImage(bitmap, sx, sy, sw, sh, 0, 0, box.width, box.height);
  drawMarks(g, marks, rect, k * scale, box);

  const ps = Math.min(1, PAGE_IMAGE_WIDTH / bitmap.width);
  const page = new OffscreenCanvas(Math.round(bitmap.width * ps), Math.round(bitmap.height * ps));
  const pg = page.getContext("2d");
  pg.drawImage(bitmap, 0, 0, page.width, page.height);
  pg.strokeStyle = MARK_COLOR;
  pg.lineWidth = 3;
  pg.strokeRect(rect.x * k * ps, rect.y * k * ps, rect.w * k * ps, rect.h * k * ps);

  return {
    image: await encode(box, "image/png"),
    page: await encode(page, "image/jpeg", 0.8),
  };
}

// The whole visible page with every spot of a batch outlined and numbered, as in the panel's markers.
async function pageShot(tab, { pins, viewportWidth }) {
  const dataUrl = await chrome.tabs.captureVisibleTab(tab.windowId, { format: "png" });
  const bitmap = await createImageBitmap(await (await fetch(dataUrl)).blob());
  const k = bitmap.width / viewportWidth;
  const ps = Math.min(1, PAGE_IMAGE_WIDTH / bitmap.width);
  const page = new OffscreenCanvas(Math.round(bitmap.width * ps), Math.round(bitmap.height * ps));
  const g = page.getContext("2d");
  g.drawImage(bitmap, 0, 0, page.width, page.height);
  drawMarks(g, pins.map((p) => ({ id: String(p.n), x: p.x, y: p.y, w: p.w, h: p.h })), { x: 0, y: 0 }, k * ps, page);
  return { page: await encode(page, "image/jpeg", 0.8) };
}

function drawMarks(g, marks, rect, s, canvas) {
  const font = Math.round(12 * Math.max(1, s));
  g.font = `bold ${font}px sans-serif`;
  g.lineWidth = Math.max(2, Math.round(s * 1.5));
  for (const m of marks) {
    const x = Math.max(0, (m.x - rect.x) * s);
    const y = Math.max(0, (m.y - rect.y) * s);
    const w = Math.min(canvas.width, (m.x - rect.x + m.w) * s) - x;
    const h = Math.min(canvas.height, (m.y - rect.y + m.h) * s) - y;
    if (w <= 0 || h <= 0) continue;
    g.strokeStyle = MARK_COLOR;
    g.strokeRect(x, y, w, h);
    const tw = g.measureText(m.id).width + font * 0.6;
    const ty = Math.min(y, canvas.height - font * 1.3);
    g.fillStyle = MARK_COLOR;
    g.fillRect(x, ty, tw, font * 1.3);
    g.fillStyle = "#fff";
    g.fillText(m.id, x + font * 0.3, ty + font * 1.02);
  }
}

async function encode(canvas, type, quality) {
  const blob = await canvas.convertToBlob({ type, quality });
  return { type, data: toBase64(new Uint8Array(await blob.arrayBuffer())) };
}

function toBase64(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

// One panel = one content port = one native host = one Claude process. Closing any end closes the rest.
chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== "glance") return;
  let open = true;
  const native = chrome.runtime.connectNative(HOST);

  native.onMessage.addListener((m) => open && port.postMessage(m));
  native.onDisconnect.addListener(() => {
    const err = chrome.runtime.lastError?.message;
    if (!open) return;
    open = false;
    port.postMessage({ type: "error", message: (err && friendly(err)) || "The helper disconnected." });
    port.disconnect();
  });
  port.onMessage.addListener((m) => open && native.postMessage(m));
  port.onDisconnect.addListener(() => {
    open = false;
    native.disconnect();
  });
});
