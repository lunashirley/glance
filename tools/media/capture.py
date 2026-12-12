"""Captures the README media from docs/media/demo.html: four panel screenshots, the demo GIF and the social preview.

Dev-only. Needs Playwright with Chrome installed, Pillow and ffmpeg on PATH:
    pip install playwright pillow
    python dev/harness_server.py            (in another terminal; serves the repo on 127.0.0.1:8765)
    python tools/media/capture.py           (writes docs/media/*.png and docs/media/demo.gif)
"""
import base64
import io
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "docs", "media")
BASE = "http://127.0.0.1:8765/docs/media/demo.html"


def open_scene(ctx, scene, height=800, width=1280):
    page = ctx.new_page()
    # A laptop-height window puts the panel beside the area instead of under it.
    page.set_viewport_size({"width": width, "height": height})
    page.goto(f"{BASE}?scene={scene}")
    page.wait_for_function("window.__glanceRoot !== undefined || document.readyState === 'complete'")
    page.wait_for_timeout(300)
    return page


def rect(page, sel):
    return page.evaluate("(s) => window.__rectOf(s)", sel)


def union(*rs, pad=0):
    x0 = min(r["x"] for r in rs) - pad
    y0 = min(r["y"] for r in rs) - pad
    x1 = max(r["x"] + r["w"] for r in rs) + pad
    y1 = max(r["y"] + r["h"] for r in rs) + pad
    return {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}


def drag(page, r, steps=12, step_hook=None):
    """Right-drags over r the way a mouse does; the page's own screenshot is handed to the fake capture first."""
    shot = base64.b64encode(page.screenshot()).decode()
    page.evaluate("(d) => (window.__shot = d)", "data:image/png;base64," + shot)
    page.mouse.move(r["x"], r["y"])
    page.mouse.down(button="right")
    for i in range(1, steps + 1):
        page.mouse.move(r["x"] + r["w"] * i / steps, r["y"] + r["h"] * i / steps)
        if step_hook:
            step_hook()
    page.mouse.up(button="right")
    page.wait_for_function("window.__panel() && !window.__panel().querySelector('.thumb:disabled')")


def click_button(page, text, hook=None, steps=10):
    b = page.evaluate("(t) => window.__buttonRect(t)", text)
    page.mouse.move(b["x"] + b["w"] / 2, b["y"] + b["h"] / 2, steps=steps)
    if hook:
        hook()
    page.mouse.click(b["x"] + b["w"] / 2, b["y"] + b["h"] / 2)


def ask(page, text):
    page.keyboard.type(text)
    page.keyboard.press("Enter")


def wait_reply(page):
    page.wait_for_function("[...window.__glanceRoot.querySelectorAll('button')].some((b) => ['Copy reply', 'Undo'].includes(b.textContent))", timeout=15000)
    page.wait_for_timeout(250)
    page.evaluate("window.__glanceRoot.querySelector('.log').scrollTop = 0")


def mark(page, r):
    """Shows where the area was dragged, in the drag box's own style, for still images."""
    page.evaluate("""(r) => {
        const d = document.createElement('div');
        Object.assign(d.style, { position: 'fixed', left: r.x + 'px', top: r.y + 'px', width: r.w + 'px', height: r.h + 'px',
            border: '2px dashed #B0893C', background: 'rgba(176,137,60,.07)', borderRadius: '3px', pointerEvents: 'none' });
        document.body.appendChild(d);
    }""", r)


def save_crop(page, area, name, pad=28):
    vp = page.viewport_size
    x0 = max(0, area["x"] - pad)
    y0 = max(0, area["y"] - pad)
    x1 = min(vp["width"], area["x"] + area["w"] + pad)
    y1 = min(vp["height"], area["y"] + area["h"] + pad)
    png = page.screenshot(clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0})
    img = Image.open(io.BytesIO(png)).convert("RGB")
    img = img.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    path = os.path.join(OUT, name)
    img.save(path, optimize=True)
    print(f"{name}: {img.width}x{img.height}, {os.path.getsize(path) // 1024} KB")


def panel_rect(page):
    return rect(page, ".panel")


def stills(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2)

    page = open_scene(ctx, "explain", 660)
    area = union(rect(page, ".plans"), rect(page, ".total"), pad=10)
    drag(page, area)
    ask(page, "What's the catch?")
    wait_reply(page)
    mark(page, area)
    save_crop(page, union(area, panel_rect(page), rect(page, "h1")), "explain.png")

    page = open_scene(ctx, "fill")
    area = union(rect(page, "#client"), pad=10)
    drag(page, area)
    ask(page, FILL_ASK)
    wait_reply(page)
    mark(page, area)
    save_crop(page, union(area, panel_rect(page), rect(page, "h1")), "fill.png")

    page = open_scene(ctx, "session")
    area = union(rect(page, "#tools"), pad=10)
    drag(page, area)
    page.evaluate("window.__glanceRoot.querySelector('[aria-label^=\"Send to\"]').click()")
    page.wait_for_function("window.__glanceRoot.querySelector('.pick .row[aria-selected=\"true\"]')")
    page.keyboard.type("Make Export CSV a real button, next to the date filter.")
    # A batch review: Alt + right-click picks two more spots, each with its own comment.
    for n, (sel, comment) in enumerate(((".pill.late", "Overdue should use our oxblood red, not orange."),
                                        ("tr:nth-child(2) td.num", "Amounts: no cents when they are zero.")), 2):
        r = rect(page, sel)
        page.keyboard.down("Alt")
        page.mouse.move(r["x"] + r["w"] / 2, r["y"] + r["h"] / 2, steps=4)
        page.wait_for_timeout(300)
        page.mouse.click(r["x"] + r["w"] / 2, r["y"] + r["h"] / 2, button="right")
        page.keyboard.up("Alt")
        page.wait_for_function(f"window.__glanceRoot.querySelectorAll('.spot input').length === {n}")
        page.wait_for_function("window.__panel().style.visibility !== 'hidden'")
        page.wait_for_timeout(200)
        page.keyboard.type(comment)
    page.mouse.move(5, 5)
    mark(page, area)
    save_crop(page, union(area, panel_rect(page), rect(page, "table"), rect(page, "h1")), "session.png")

    page = open_scene(ctx, "dark", 660)
    area = union(rect(page, "#chart"), pad=10)
    drag(page, area)
    ask(page, "What should I notice here?")
    wait_reply(page)
    mark(page, area)
    save_crop(page, union(area, panel_rect(page), rect(page, ".kpis"), rect(page, "h1")), "dark.png")
    ctx.close()


FILL_ASK = "Fill this in for Brightwater Studio: Mara Lindqvist, mara@brightwater.example, Sweden, net 30, invoices by email"


def gif(browser):
    ctx = browser.new_context(viewport={"width": 1140, "height": 650}, device_scale_factor=1)
    page = open_scene(ctx, "fill", 650, 1140)
    page.evaluate("window.__showCursor()")
    frames = []

    def snap(ms=80):
        frames.append((page.screenshot(), ms))

    def hold(total_ms, every=160):
        for _ in range(max(1, total_ms // every)):
            page.wait_for_timeout(every)
            snap(every)

    page.mouse.move(640, 420)
    page.evaluate("window.__caption('<b>Right-drag</b> over any part of a page')")
    area = union(rect(page, "#client"), pad=10)
    page.mouse.move(area["x"], area["y"], steps=8)
    snap(700)
    drag(page, area, steps=14, step_hook=lambda: snap(60))
    hold(900)
    page.evaluate("window.__caption('Ask in your own words')")
    for i, ch in enumerate(FILL_ASK):
        page.keyboard.type(ch)
        if i % 3 == 2:
            snap(45)
    snap(500)
    page.keyboard.press("Enter")
    page.evaluate("window.__caption('Glance fills it in and shows what it wrote')")
    for _ in range(40):
        snap(90)
        if page.evaluate("[...window.__glanceRoot.querySelectorAll('button')].some((b) => b.textContent === 'Undo')"):
            break
    hold(2400)
    page.evaluate("window.__caption('Changed your mind? <b>Undo</b>')")
    click_button(page, "Undo", hook=lambda: snap(400), steps=6)
    hold(2400)
    ctx.close()

    tmp = tempfile.mkdtemp()
    try:
        lines = []
        for i, (png, ms) in enumerate(frames):
            p = os.path.join(tmp, f"{i:04d}.png")
            with open(p, "wb") as f:
                f.write(png)
            lines += [f"file '{p}'", f"duration {ms / 1000:.3f}"]
        lines.append(f"file '{p}'")
        listing = os.path.join(tmp, "frames.txt")
        with open(listing, "w") as f:
            f.write("\n".join(lines).replace("\\", "/"))
        out = os.path.join(OUT, "demo.gif")
        vf = "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing, "-vf", vf, "-loop", "0", out], check=True)
        print(f"demo.gif: {len(frames)} frames, {os.path.getsize(out) // 1024} KB")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def social(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 640}, device_scale_factor=1)
    page = ctx.new_page()
    page.goto("http://127.0.0.1:8765/tools/media/social.html")
    page.wait_for_timeout(400)
    path = os.path.join(OUT, "social-preview.png")
    Image.open(io.BytesIO(page.screenshot())).convert("RGB").save(path, optimize=True)
    print(f"social-preview.png: {os.path.getsize(path) // 1024} KB")
    ctx.close()


if __name__ == "__main__":
    which = sys.argv[1:] or ["stills", "gif", "social"]
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for name in which:
            globals()[name](browser)
        browser.close()
