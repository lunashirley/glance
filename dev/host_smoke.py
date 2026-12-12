"""Drive host/glance_host.py the way Chrome does: warm up, then two turns, an image on the first, fill-in on the second."""
import base64
import json
import os
import struct
import subprocess
import sys
import time
import zlib

HOST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "host", "glance_host.py")


def tiny_png(w=60, h=30, rgb=(22, 35, 63)):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def frame(obj):
    data = json.dumps(obj).encode()
    return struct.pack("<I", len(data)) + data


def read(proc):
    header = proc.stdout.read(4)
    if len(header) < 4:
        return None
    return json.loads(proc.stdout.read(struct.unpack("<I", header)[0]))


def turn(proc, text, images=None):
    start = time.time()
    proc.stdin.write(frame({"type": "ask", "text": text, "images": images}))
    proc.stdin.flush()
    reply = ""
    while True:
        m = read(proc)
        if m is None:
            sys.exit("host closed the pipe")
        if m["type"] == "delta":
            reply += m["text"]
        elif m["type"] == "ready":
            print(f"  ready: model={m['model']} auth={m['auth']}")
        elif m["type"] in ("done", "error"):
            print(f"  {m['type']} ok={m.get('ok')} in {time.time() - start:.1f}s")
            if m["type"] == "error":
                print("  ", m["message"])
            return reply


def main():
    proc = subprocess.Popen([sys.executable, "-u", HOST], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    proc.stdin.write(frame({"type": "warm"}))
    proc.stdin.flush()
    print("hello:", read(proc))
    first = (
        "Page: Signup\nAddress: https://example.test/signup\n\n"
        'Text inside the box:\n"""\nCreate your account\nFull name\nEmail\nPlan\n"""\n\n'
        "Form fields inside the box:\n"
        '- f1: input type=text "Full name" value=""\n'
        '- f2: input type=email "Email" value=""\n'
        '- f3: select "Plan" value="free" options: free=Free | pro=Pro\n\n'
        "My question: What colour is the screenshot, and what is this form for? One line each."
    )
    print("turn 1:")
    print(turn(proc, first, [{"type": "image/png", "data": base64.b64encode(tiny_png()).decode()}]))
    print("turn 2:")
    print(turn(proc, "Fill it in. I'm Ada Test, ada@example.test, I want Pro."))
    proc.stdin.close()
    proc.wait(timeout=15)
    print("host exit code:", proc.returncode)


if __name__ == "__main__":
    main()
