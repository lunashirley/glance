"""Checks a real macOS install of Glance, for .github/workflows/macos-install.yml.

    python3 tools/mac_install_check.py installed   files, browser manifests, and the helper answering like Chrome asks it
    python3 tools/mac_install_check.py removed     nothing left behind after install.sh --uninstall

Runs with macOS's own python3 (3.9), so no newer syntax.
"""
import json
import os
import struct
import subprocess
import sys

HOME = os.path.expanduser("~")
SUPPORT = os.path.join(HOME, "Library", "Application Support")
TARGET = os.path.join(SUPPORT, "Glance")
LAUNCHER = os.path.join(TARGET, "glance_host.sh")
MANIFESTS = {b: os.path.join(SUPPORT, f, "NativeMessagingHosts", "com.luna.glance.json")
             for b, f in (("Chrome", "Google/Chrome"), ("Edge", "Microsoft Edge"))}
EXT_ID = "nkpfdjojbffohedppniifkgagohlghoa"
failures = []


def check(ok, label, detail=""):
    print(("PASS " if ok else "FAIL ") + label + (": " + str(detail) if detail != "" else ""))
    if not ok:
        failures.append(label)


def ask_helper(path, msg):
    """What Chrome does: start the manifest's path with the extension origin and a bare Dock-like environment,
    write one 4-byte length-prefixed JSON message, read one reply framed the same way."""
    data = json.dumps(msg).encode()
    env = {"HOME": HOME, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "TMPDIR": os.environ.get("TMPDIR", "/tmp")}
    r = subprocess.run([path, "chrome-extension://%s/" % EXT_ID], input=struct.pack("<I", len(data)) + data,
                       capture_output=True, env=env, timeout=120)
    out = r.stdout
    if len(out) < 4:
        return {"error": "no reply, exit %s, stderr: %s" % (r.returncode, r.stderr.decode(errors="replace")[-500:])}
    size = struct.unpack("<I", out[:4])[0]
    return json.loads(out[4:4 + size])


def installed():
    check(os.path.isdir(TARGET), "helper folder exists", TARGET)
    for name in ("glance_host.py", "glance_mcp.py", "glance_hook.py", "glance_link.py", "config.json", "extension/manifest.json"):
        check(os.path.isfile(os.path.join(TARGET, name)), "installed " + name)
    check(os.access(LAUNCHER, os.X_OK), "glance_host.sh is executable")
    q = subprocess.run(["xattr", "-p", "com.apple.quarantine", LAUNCHER], capture_output=True)
    check(q.returncode != 0, "glance_host.sh is not quarantined")
    with open(os.path.join(TARGET, "config.json")) as f:
        claude = json.load(f)["claude"]
    check(os.access(claude, os.X_OK), "config.json names an executable claude", claude)
    with open(os.path.join(TARGET, "extension", "manifest.json")) as f:
        version = json.load(f)["version"]

    for browser, path in sorted(MANIFESTS.items()):
        m = {}
        if os.path.isfile(path):
            with open(path) as f:
                m = json.load(f)
        check(m.get("name") == "com.luna.glance" and m.get("type") == "stdio" and m.get("path") == LAUNCHER
              and m.get("allowed_origins") == ["chrome-extension://%s/" % EXT_ID],
              browser + " manifest points at glance_host.sh for the Glance extension only", path)

    path = json.load(open(MANIFESTS["Chrome"]))["path"]
    doc = ask_helper(path, {"type": "doctor"})
    print("doctor reply:", json.dumps(doc))
    check(doc.get("ok") is True and doc.get("version") == version, "doctor answers with the installed version", version)
    check(doc.get("folder") == TARGET, "helper runs from the installed folder")
    check(bool(doc.get("claudeVersion")), "helper finds Claude Code from Chrome's bare PATH", doc.get("claudeVersion"))
    check(doc.get("python", "").startswith("/usr/bin/") or "CommandLineTools" in doc.get("python", "")
          or "Xcode" in doc.get("python", ""), "helper uses macOS's own Python", doc.get("python"))
    print("Claude Code sign-in (expected false on CI):", (doc.get("auth") or {}).get("loggedIn"))

    # A session transcript like Claude Code writes, so the picker has something real to find.
    work = os.path.realpath(os.environ.get("GITHUB_WORKSPACE") or os.getcwd())
    folder = os.path.join(HOME, ".claude", "projects", "-glance-ci")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "ci-session.jsonl"), "w") as f:
        f.write(json.dumps({"type": "user", "cwd": work, "message": {"role": "user", "content": "Fix the signup form"}}) + "\n")
    proj = ask_helper(path, {"type": "projects", "origin": "https://example.com"})
    print("projects reply:", json.dumps(proj))
    hit = [p for p in proj.get("projects") or [] if p.get("path") == work]
    check(proj.get("ok") is True and len(hit) == 1 and hit[0].get("title") == "Fix the signup form",
          "projects lists the Claude Code session's folder", work)


def removed():
    check(not os.path.exists(TARGET), "helper folder removed", TARGET)
    for browser, path in sorted(MANIFESTS.items()):
        check(not os.path.exists(path), browser + " manifest removed", path)


if __name__ == "__main__":
    {"installed": installed, "removed": removed}[sys.argv[1]]()
    print("\nALL PASSED" if not failures else "\n%d FAILED: %s" % (len(failures), ", ".join(failures)))
    sys.exit(1 if failures else 0)
