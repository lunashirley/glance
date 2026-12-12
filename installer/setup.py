"""Install or remove Glance for this user. Install Glance.cmd (Windows) and install.sh (macOS) call this after
finding Python and Claude Code.

    python setup.py install   --python P --claude C [--target DIR] [--platform win32|darwin] [--home DIR] [--dry-run]
    python setup.py uninstall [--claude C] [--target DIR] [--platform ...] [--home DIR] [--dry-run]

--dry-run writes the files into --target but changes no registry key, browser folder or Claude Code config; it
prints those changes instead. --platform and --home let the macOS layout be checked on any machine.
"""
import argparse
import base64
import hashlib
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys

NAME = "com.luna.glance"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELPER_FILES = ("glance_host.py", "glance_mcp.py", "glance_hook.py", "glance_link.py")
WIN_KEYS = (("Chrome", r"Software\Google\Chrome\NativeMessagingHosts"), ("Edge", r"Software\Microsoft\Edge\NativeMessagingHosts"))
MAC_DIRS = (("Chrome", "Google/Chrome"), ("Edge", "Microsoft Edge"))


class Problem(Exception):
    pass


def extension_id():
    # Unpacked extensions get their ID from the manifest key: first 16 bytes of SHA-256, hex digits mapped to a-p.
    with open(os.path.join(ROOT, "extension", "manifest.json"), encoding="utf-8") as f:
        key = json.load(f)["key"]
    digest = hashlib.sha256(base64.b64decode(key)).hexdigest()[:32]
    return "".join(chr(ord("a") + int(c, 16)) for c in digest)


def default_target(platform, home):
    if platform == "win32":
        return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local"), "Glance")
    return os.path.join(home, "Library", "Application Support", "Glance")


def mac_manifest_paths(home):
    base = os.path.join(home, "Library", "Application Support")
    return [(browser, os.path.join(base, folder, "NativeMessagingHosts", NAME + ".json")) for browser, folder in MAC_DIRS]


def write(path, text, mode=None):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    if mode:
        os.chmod(path, mode)


def copy_files(target):
    os.makedirs(target, exist_ok=True)
    for name in HELPER_FILES:
        shutil.copyfile(os.path.join(ROOT, "host", name), os.path.join(target, name))
    ext = os.path.join(target, "extension")
    if os.path.isdir(ext):
        shutil.rmtree(ext)
    shutil.copytree(os.path.join(ROOT, "extension"), ext)
    return ext


def write_launcher(target, platform, python):
    if platform == "win32":
        path = os.path.join(target, "glance_host.bat")
        write(path, f'@echo off\r\n"{python}" -u "%~dp0glance_host.py" %*\r\n')
    else:
        # Chrome started from the Dock has a bare PATH; keep the installing shell's, so an npm-installed claude finds node.
        path = os.path.join(target, "glance_host.sh")
        write(path, "#!/bin/bash\n"
                    f"export PATH={shlex.quote(os.environ.get('PATH', '/usr/bin:/bin'))}\n"
                    f'exec {shlex.quote(python)} -u "$(dirname "$0")/glance_host.py" "$@"\n',
              stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    return path


def write_config(target, claude):
    path = os.path.join(target, "config.json")
    model = "sonnet"
    try:
        with open(path, encoding="utf-8-sig") as f:
            model = json.load(f).get("model") or model
    except (OSError, ValueError):
        pass
    write(path, json.dumps({"claude": claude, "model": model}, indent=2) + "\n")
    return model


def install(a):
    target = a.target
    ext = copy_files(target)
    launcher = write_launcher(target, a.platform, a.python)
    model = write_config(target, a.claude)
    ext_id = extension_id()
    manifest = {
        "name": NAME,
        "description": "Glance helper: relays chats to Claude Code",
        "path": launcher,
        "type": "stdio",
        "allowed_origins": [f"chrome-extension://{ext_id}/"],
    }
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    manifest_path = os.path.join(target, NAME + ".json")
    write(manifest_path, manifest_text)

    print(f"Helper files : {target}")
    print(f"Extension    : {ext}")
    print(f"Extension ID : {ext_id}")
    print(f"Python       : {a.python}")
    print(f"Claude Code  : {a.claude}")
    print(f"Model        : {model} (change it in config.json)")
    if a.dry_run:
        print("\nHelper manifest:\n" + manifest_text)
    register(a, manifest_path, manifest_text)


def register(a, manifest_path, manifest_text):
    if a.platform == "win32":
        for browser, key in WIN_KEYS:
            cmd = f'reg add "HKCU\\{key}\\{NAME}" /ve /d "{manifest_path}" /f'
            if a.dry_run:
                print(f"[dry-run] {browser}: {cmd}")
                continue
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key + "\\" + NAME) as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, manifest_path)
            print(f"Registered for {browser}.")
    else:
        for browser, path in mac_manifest_paths(a.home):
            if a.dry_run:
                print(f"[dry-run] {browser}: write {path}")
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            write(path, manifest_text)
            print(f"Registered for {browser}.")


def uninstall(a):
    link = os.path.join(a.target, "glance_link.py")
    if os.path.exists(link):
        cmd = [sys.executable, link, "--remove"] + ([a.claude] if a.claude else []) + (["--dry-run"] if a.dry_run else [])
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=a.target)
        out = (r.stdout + r.stderr).strip()
        print("\n".join(("[dry-run] " if a.dry_run else "") + line for line in out.splitlines()))
    if a.platform == "win32":
        for browser, key in WIN_KEYS:
            if a.dry_run:
                print(f'[dry-run] {browser}: reg delete "HKCU\\{key}\\{NAME}" /f')
                continue
            import winreg
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key + "\\" + NAME)
                print(f"Unregistered from {browser}.")
            except FileNotFoundError:
                pass
    else:
        for browser, path in mac_manifest_paths(a.home):
            if a.dry_run:
                print(f"[dry-run] {browser}: delete {path}")
            elif os.path.exists(path):
                os.remove(path)
                print(f"Unregistered from {browser}.")
    if a.dry_run:
        print(f"[dry-run] delete folder {a.target}")
        return
    if os.path.isdir(a.target):
        failed = []
        shutil.rmtree(a.target, onerror=lambda fn, p, exc: failed.append(p))
        if failed:
            raise Problem(f"Some files in {a.target} are in use. Close Chrome and Edge, then run the uninstaller again.")
        print(f"Deleted {a.target}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("install", "uninstall"))
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--claude", default="")
    p.add_argument("--target")
    p.add_argument("--platform", default="win32" if sys.platform == "win32" else "darwin")
    p.add_argument("--home", default=os.path.expanduser("~"))
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    a.target = os.path.abspath(a.target or default_target(a.platform, a.home))
    try:
        (install if a.action == "install" else uninstall)(a)
    except (Problem, OSError) as e:
        print(f"\nGlance could not finish: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
