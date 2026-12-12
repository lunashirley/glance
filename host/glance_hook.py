"""UserPromptSubmit hook: tells a Claude Code session when Glance notes wait in its project.

Run with --install / --uninstall (add --dry-run to only print) to add or remove the hook in ~/.claude/settings.json.
"""
import json
import os
import sys


def count_notes():
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    if not project:
        try:
            project = json.loads(sys.stdin.read() or "{}").get("cwd")
        except ValueError:
            project = None
    try:
        return sum(1 for f in os.listdir(os.path.join(project or os.getcwd(), ".glance", "inbox")) if f.endswith(".md"))
    except OSError:
        return 0


def hook():
    n = count_notes()
    if n:
        print(f"{n} new Glance note{'s' if n > 1 else ''} from the user's browser; read {'them' if n > 1 else 'it'} with glance_inbox.")


SETTINGS = os.path.join(os.path.expanduser("~"), ".claude", "settings.json")
MARK = "glance_hook.py"


def _load():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def current_entry():
    """The command of the Glance hook in the user settings, or None."""
    try:
        groups = _load().get("hooks", {}).get("UserPromptSubmit", [])
    except (OSError, ValueError, AttributeError):
        return None
    for g in groups:
        for h in g.get("hooks", []):
            if MARK in h.get("command", ""):
                return h["command"]
    return None


def configure(install, dry_run, python):
    """Add (install) or remove the Glance hook; returns the change as lines. dry_run only describes it."""
    settings = _load()
    groups = settings.setdefault("hooks", {}).setdefault("UserPromptSubmit", [])
    kept = []
    for g in groups:
        g = dict(g, hooks=[h for h in g.get("hooks", []) if MARK not in h.get("command", "")])
        if g["hooks"]:
            kept.append(g)
    entry = None
    if install:
        entry = {"hooks": [{"type": "command", "command": f'"{python}" "{os.path.abspath(__file__)}"', "timeout": 5}]}
        kept.append(entry)
    if kept == groups:
        return [f"{SETTINGS}: no change needed."]
    lines = []
    if len([g for g in groups if g not in kept]) and install:
        lines.append(f"In {SETTINGS}: replace the old Glance hook.")
    lines.append(f"In {SETTINGS}, add under hooks.UserPromptSubmit: {json.dumps(entry)}" if install
                 else f"In {SETTINGS}: remove the Glance hook from hooks.UserPromptSubmit.")
    if dry_run:
        return lines
    if kept:
        settings["hooks"]["UserPromptSubmit"] = kept
    else:
        del settings["hooks"]["UserPromptSubmit"]
        if not settings["hooks"]:
            del settings["hooks"]
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    tmp = SETTINGS + ".glance-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, SETTINGS)
    return lines


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--install" in args or "--uninstall" in args:
        print("\n".join(configure("--install" in args, "--dry-run" in args, sys.executable)))
    else:
        hook()
