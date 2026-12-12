"""Send to session wiring: the `glance` MCP server and the UserPromptSubmit hook in Claude Code's user config.

The welcome page asks for status(), shows plan() to the user and only then calls apply().
"""
import json
import os
import subprocess
import sys

import glance_hook

HERE = os.path.dirname(os.path.abspath(__file__))
MCP_SERVER = os.path.join(HERE, "glance_mcp.py")
HOOK = os.path.join(HERE, "glance_hook.py")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _claude(claude, *args, timeout=30):
    r = subprocess.run([claude, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, cwd=os.path.expanduser("~"), creationflags=NO_WINDOW)
    return r.returncode, (r.stdout + r.stderr).strip()


def mcp_entry(claude):
    """`claude mcp get glance` output, or None when no server of that name is configured."""
    code, out = _claude(claude, "mcp", "get", "glance")
    return out if code == 0 else None


def _norm(path):
    return os.path.normcase(os.path.normpath(path))


def status(claude):
    mcp = mcp_entry(claude) if claude else None
    hook = glance_hook.current_entry()
    mcp_ok = bool(mcp) and _norm(MCP_SERVER) in _norm(mcp)
    hook_ok = bool(hook) and _norm(HOOK) in _norm(hook)
    if mcp_ok and hook_ok:
        state = "on"
    elif mcp or hook:
        state = "outdated"
    else:
        state = "off"
    return {"state": state, "mcp": mcp, "hook": hook, "settings": glance_hook.SETTINGS}


def _mcp_steps(claude, enable):
    """(remove, add) for the MCP server; an entry that already points at this install stays."""
    mcp = mcp_entry(claude)
    current = bool(mcp) and _norm(MCP_SERVER) in _norm(mcp)
    if enable:
        return bool(mcp) and not current, not current
    return bool(mcp), False


def plan(claude, enable):
    """The exact changes apply() would make, as lines to show the user."""
    remove, add = _mcp_steps(claude, enable) if claude else (False, False)
    lines = []
    if remove:
        lines.append("Run: claude mcp remove --scope user glance")
    if add:
        lines.append(f'Run: claude mcp add --scope user glance -- "{sys.executable}" "{MCP_SERVER}"')
    hook = glance_hook.configure(enable, dry_run=True, python=sys.executable)
    lines += [line for line in hook if not line.endswith("no change needed.")]
    return lines or ["Nothing to change."]


def apply(claude, enable):
    if not claude:
        raise RuntimeError("Claude Code wasn't found, so its config can't be changed.")
    remove, add = _mcp_steps(claude, enable)
    if remove:
        code, out = _claude(claude, "mcp", "remove", "--scope", "user", "glance")
        if code != 0:
            raise RuntimeError(f"claude mcp remove failed: {out[-300:]}")
    if add:
        code, out = _claude(claude, "mcp", "add", "--scope", "user", "glance", "--", sys.executable, MCP_SERVER)
        if code != 0:
            raise RuntimeError(f"claude mcp add failed: {out[-300:]}")
    glance_hook.configure(enable, dry_run=False, python=sys.executable)
    return status(claude)


if __name__ == "__main__":
    # Used by the uninstaller: python glance_link.py --remove <claude> [--dry-run]
    args = sys.argv[1:]
    if args[:1] == ["--remove"]:
        exe = args[1] if len(args) > 1 and args[1] != "--dry-run" else None
        if "--dry-run" in args:
            print("\n".join(plan(exe, False) if exe else glance_hook.configure(False, dry_run=True, python=sys.executable)))
        else:
            if exe:
                apply(exe, False)
            else:
                glance_hook.configure(False, dry_run=False, python=sys.executable)
            print("Send to session removed from Claude Code's config.")
