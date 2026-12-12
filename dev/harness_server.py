"""Serves this folder for dev/harness.html and answers its fake sendNativeMessage by running the real helper.

    python dev/harness_server.py        then open http://127.0.0.1:8765/dev/harness.html

Each POST /native starts host/glance_host.py, sends one framed message and returns its first reply, as Chrome does.
"""
import functools
import http.server
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HOST = os.path.join(ROOT, "host", "glance_host.py")
PORT = 8765


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        # Other sites open in the browser could post here too; the custom header forces a CORS preflight they fail.
        if self.path != "/native" or self.headers.get("X-Glance-Harness") != "1":
            return self.send_error(403)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        proc = subprocess.run([sys.executable, "-u", HOST], input=len(body).to_bytes(4, "little") + body, capture_output=True, timeout=60)
        out = proc.stdout
        reply = out[4:4 + int.from_bytes(out[:4], "little")] if len(out) >= 4 else json.dumps({"ok": False, "error": "helper gave no answer"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)


if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=ROOT))
    print(f"http://127.0.0.1:{PORT}/dev/harness.html")
    server.serve_forever()
