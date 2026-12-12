"""Checks the installers without touching the real registry or Claude Code config.

    python tools/install_smoke.py

Windows: the PowerShell installer in -DryRun mode into a temp folder, its friendly stops when Python or Claude Code
is missing, the installed helper answering `doctor` through its .bat, and the Send to session switch in a throwaway
home folder. macOS layout: install.sh run through bash with a fake home and a fake claude. Prints PASS/FAIL per step.
"""
import re
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_ID = "nkpfdjojbffohedppniifkgagohlghoa"
failures = []


HOST_VERSION = re.search(r'^VERSION = "([^"]+)"', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "host", "glance_host.py"), encoding="utf-8").read(), re.M).group(1)


def check(ok, label, detail=""):
    print(("PASS " if ok else "FAIL ") + label + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(label)


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith("CLAUDE_CODE_") or k.startswith("CLAUDE_AGENT_SDK") or k in ("CLAUDECODE", "CLAUDE_PROJECT_DIR", "CLAUDE_PID"))}
    env.update(extra)
    return env


def ps(*args, env=None):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ROOT, "installer", "windows.ps1"), *args],
                       capture_output=True, text=True, env=env or clean_env(), timeout=120)
    return r.returncode, r.stdout + r.stderr


def raw_error(out):
    return any(s in out for s in ("CategoryInfo", "FullyQualifiedErrorId", "Traceback"))


def native(cmd, msg, env=None):
    """What chrome.runtime.sendNativeMessage does: start the helper, send one message, read one reply."""
    data = json.dumps(msg).encode()
    r = subprocess.run(cmd, input=struct.pack("<I", len(data)) + data, capture_output=True, env=env or clean_env(), timeout=120)
    out = r.stdout
    return json.loads(out[4:4 + struct.unpack("<I", out[:4])[0]]) if len(out) >= 4 else {"error": r.stderr.decode(errors="replace")}


def real_mcp_entry():
    r = subprocess.run(["claude", "mcp", "get", "glance"], capture_output=True, text=True, encoding="utf-8", env=clean_env(), shell=sys.platform == "win32")
    return r.returncode, r.stdout


def windows(tmp):
    target = os.path.join(tmp, "Glance win")
    code, out = ps("-DryRun", "-Target", target)
    check(code == 0, "windows dry-run install exits 0")
    check(f"chrome-extension://{EXT_ID}/" in out, "manifest allows only the Glance extension ID")
    manifest_path = os.path.join(target, "com.luna.glance.json")
    for browser, key in (("Chrome", r"Software\Google\Chrome"), ("Edge", r"Software\Microsoft\Edge")):
        check(f'reg add "HKCU\\{key}\\NativeMessagingHosts\\com.luna.glance" /ve /d "{manifest_path}" /f' in out,
              f"{browser} registry command points at the installed manifest")
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    bat = os.path.join(target, "glance_host.bat")
    check(manifest["path"] == bat and os.path.exists(bat), "manifest path is the installed glance_host.bat")
    check(os.path.exists(os.path.join(target, "extension", "manifest.json")), "extension copied to the stable folder")
    with open(os.path.join(target, "config.json"), encoding="utf-8") as f:
        check(os.path.exists(json.load(f)["claude"]), "config.json names an existing claude")

    reply = native(["cmd", "/c", bat], {"type": "doctor"})
    check(reply.get("version") == HOST_VERSION and reply.get("folder") == target, "installed helper answers doctor from the stable folder",
          f"{reply.get('claudeVersion')}, logged in: {(reply.get('auth') or {}).get('loggedIn')}")

    # Missing prerequisites: strip PATH and the fallback folders.
    empty = os.path.join(tmp, "empty")
    os.makedirs(empty, exist_ok=True)
    sysdir = os.path.join(os.environ["SystemRoot"], "System32")
    bare = clean_env(PATH=sysdir + ";" + os.path.join(sysdir, "WindowsPowerShell", "v1.0"), LOCALAPPDATA=empty, ProgramFiles=empty)
    code, out = ps("-DryRun", "-Target", os.path.join(tmp, "nopy"), env=bare)
    check(code == 1 and "python.org" in out and "Add python.exe to PATH" in out and not raw_error(out), "no Python: plain stop with the fix", out.strip().splitlines()[-3])
    pydir = os.path.dirname(sys.executable)
    noclaude = dict(bare, PATH=bare["PATH"] + ";" + pydir, USERPROFILE=empty, APPDATA=empty)
    code, out = ps("-DryRun", "-Target", os.path.join(tmp, "noclaude"), env=noclaude)
    check(code == 1 and "code.claude.com/docs/en/setup" in out and not raw_error(out), "no Claude Code: plain stop with the fix", out.strip().splitlines()[-3])

    # Send to session in a throwaway home; the real config must not change.
    home = os.path.join(tmp, "home")
    os.makedirs(home, exist_ok=True)
    before = real_mcp_entry()
    henv = clean_env(USERPROFILE=home, HOME=home, CLAUDE_CONFIG_DIR=os.path.join(home, ".claude"))
    status = native(["cmd", "/c", bat], {"type": "session", "action": "status"}, henv)
    check(status.get("state") == "off", "switch starts off in a fresh home", status.get("state") or str(status))
    plan = native(["cmd", "/c", bat], {"type": "session", "action": "plan", "enable": True}, henv)
    lines = plan.get("lines", [])
    check(any("claude mcp add --scope user glance" in l and os.path.join(target, "glance_mcp.py") in l for l in lines)
          and any("hooks.UserPromptSubmit" in l and "glance_hook.py" in l for l in lines), "plan shows the exact MCP and hook change", f"{len(lines)} lines")
    on = native(["cmd", "/c", bat], {"type": "session", "action": "apply", "enable": True}, henv)
    check(on.get("state") == "on", "switch on adds both", on.get("state") or on.get("error", ""))
    with open(os.path.join(home, ".claude", "settings.json"), encoding="utf-8") as f:
        check(os.path.join(target, "glance_hook.py").replace("\\", "\\\\") in f.read(), "hook points at the stable folder")
    off = native(["cmd", "/c", bat], {"type": "session", "action": "apply", "enable": False}, henv)
    check(off.get("state") == "off", "switch off removes both", off.get("state") or off.get("error", ""))
    check(real_mcp_entry() == before, "real Claude Code MCP config unchanged")

    code, out = ps("-Uninstall", "-DryRun", "-Target", target)
    check(code == 0 and out.count("reg delete") == 2 and "delete folder" in out, "windows dry-run uninstall lists both keys and the folder")


def mac(tmp):
    bash = shutil.which("bash")
    if not bash:
        print("SKIP macOS layout: no bash")
        return
    home = os.path.join(tmp, "mac home")
    fake = os.path.join(tmp, "fakebin")
    os.makedirs(fake, exist_ok=True)
    with open(os.path.join(fake, "claude"), "w", newline="\n") as f:
        f.write('#!/bin/bash\n[ "$1" = --version ] && { echo "9.9.9 (Claude Code)"; exit 0; }\nexit 1\n')
    env = clean_env(GLANCE_PYTHON=sys.executable.replace("\\", "/"), GLANCE_HOME=home, USERPROFILE=home, HOME=home)
    env["PATH"] = fake + os.pathsep + env["PATH"]
    r = subprocess.run([bash, os.path.join(ROOT, "install.sh")], capture_output=True, text=True, env=env, timeout=120)
    out = r.stdout + r.stderr
    check(r.returncode == 0 and "9.9.9" in out, "install.sh runs", out.strip().splitlines()[-1] if out.strip() else "")
    target = os.path.join(home, "Library", "Application Support", "Glance")
    launcher = os.path.join(target, "glance_host.sh")
    for browser, folder in (("Chrome", "Google/Chrome"), ("Edge", "Microsoft Edge")):
        path = os.path.join(home, "Library", "Application Support", *folder.split("/"), "NativeMessagingHosts", "com.luna.glance.json")
        ok = os.path.exists(path)
        if ok:
            with open(path, encoding="utf-8") as f:
                m = json.load(f)
            ok = os.path.normpath(m["path"]) == os.path.normpath(launcher) and m["allowed_origins"] == [f"chrome-extension://{EXT_ID}/"]
        check(ok, f"macOS {browser} manifest points at glance_host.sh")
    with open(launcher, encoding="utf-8") as f:
        sh = f.read()
    check(sh.startswith("#!/bin/bash\nexport PATH=") and "exec " in sh and "glance_host.py" in sh, "glance_host.sh keeps PATH and runs the helper")
    r = subprocess.run([bash, os.path.join(ROOT, "install.sh"), "--uninstall"], capture_output=True, text=True, env=env, timeout=120)
    left = [p for p in (target, os.path.join(home, "Library", "Application Support", "Google", "Chrome", "NativeMessagingHosts", "com.luna.glance.json")) if os.path.exists(p)]
    check(r.returncode == 0 and not left, "install.sh --uninstall removes the folder and manifests", ", ".join(left))


def main():
    tmp = tempfile.mkdtemp(prefix="glance-install-smoke-")
    print("temp folder:", tmp)
    try:
        if sys.platform == "win32":
            windows(tmp)
        mac(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nALL PASSED" if not failures else f"\n{len(failures)} FAILED: {', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
