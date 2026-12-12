"""Builds dist/Glance-<version>.zip for sharing: extension, helper, installers and a short install readme.

    python tools/package.py
"""
import json
import sys
import re
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["Install Glance.cmd", "Uninstall Glance.cmd", "install.sh", "installer/setup.py", "installer/windows.ps1",
         "host/glance_host.py", "host/glance_mcp.py", "host/glance_hook.py", "host/glance_link.py"]


def main():
    with open(os.path.join(ROOT, "extension", "manifest.json"), encoding="utf-8") as f:
        version = json.load(f)["version"]
    with open(os.path.join(ROOT, "host", "glance_host.py"), encoding="utf-8") as f:
        helper = re.search(r'^VERSION = "([^"]+)"', f.read(), re.M).group(1)
    if helper != version:
        sys.exit(f"Version mismatch: extension {version}, helper {helper}. Bump VERSION in host/glance_host.py.")
    top = f"Glance-{version}"
    files = list(FILES)
    for folder, _, names in os.walk(os.path.join(ROOT, "extension")):
        files += [os.path.relpath(os.path.join(folder, n), ROOT).replace("\\", "/") for n in names]
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", top + ".zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files):
            info = zipfile.ZipInfo.from_file(os.path.join(ROOT, rel), f"{top}/{rel}")
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if rel.endswith(".sh") else 0o644) << 16
            with open(os.path.join(ROOT, rel), "rb") as f:
                z.writestr(info, f.read())
        with open(os.path.join(ROOT, "tools", "INSTALL.txt"), "rb") as f:
            z.writestr(f"{top}/READ ME FIRST.txt", f.read())
    print(f"{out} ({len(files) + 1} files, {os.path.getsize(out) // 1024} KB)")


if __name__ == "__main__":
    main()
