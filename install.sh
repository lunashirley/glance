#!/bin/bash
# Glance installer for macOS (beta). .github/workflows/macos-install.yml runs it on a real Mac.
#   bash install.sh               install for Chrome and Edge
#   bash install.sh --uninstall   remove it
#   bash install.sh --dry-run     write files to a temp folder, change nothing else
cd "$(dirname "$0")" || exit 1
ROOT="$(pwd)"
CLAUDE_URL="https://code.claude.com/docs/en/setup"

fail() {
  echo
  for line in "$@"; do echo "$line"; done
  exit 1
}

MODE=install
DRY=""
for arg in "$@"; do
  case "$arg" in
    --uninstall) MODE=uninstall ;;
    --dry-run) DRY="--dry-run" ;;
  esac
done

# GLANCE_PYTHON, GLANCE_HOME and GLANCE_TARGET exist for testing this script off a Mac.
PY="${GLANCE_PYTHON:-/usr/bin/python3}"
HOME_DIR="${GLANCE_HOME:-$HOME}"
TARGET="${GLANCE_TARGET:-}"
if [ -n "$DRY" ] && [ -z "$TARGET" ]; then TARGET="${TMPDIR:-/tmp}/glance-dry-run"; fi

if [ -z "${GLANCE_PYTHON:-}" ] && ! xcode-select -p >/dev/null 2>&1; then
  fail "Glance needs Python, which comes with Apple's command line tools." \
       "Run this command, click Install in the window that opens, then run the Glance installer again:" \
       "  xcode-select --install"
fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null ||
  fail "Glance needs Python 3.9 or later. Update macOS's command line tools (xcode-select --install), then try again."

CLAUDE="$(command -v claude 2>/dev/null)"
for c in "$HOME/.local/bin/claude" /opt/homebrew/bin/claude /usr/local/bin/claude; do
  if [ -z "$CLAUDE" ] && [ -x "$c" ]; then CLAUDE="$c"; fi
done

if [ "$MODE" = uninstall ]; then
  "$PY" "$ROOT/installer/setup.py" uninstall --platform darwin --home "$HOME_DIR" --claude "$CLAUDE" \
    ${TARGET:+--target "$TARGET"} $DRY || exit 1
  echo
  echo "Last step: remove Glance in chrome://extensions (or edge://extensions)."
  exit 0
fi

echo "Installing Glance (macOS beta)..."
if [ -z "$CLAUDE" ] || ! VERSION="$("$CLAUDE" --version 2>/dev/null)"; then
  fail "Glance needs Claude Code, and it was not found." \
       "1. Install it: $CLAUDE_URL" \
       "2. Open a new Terminal window, run \"claude\" once and sign in with your Claude account." \
       "3. Run this installer again."
fi
echo "Found Claude Code $VERSION"

"$PY" "$ROOT/installer/setup.py" install --platform darwin --home "$HOME_DIR" --python "$PY" --claude "$CLAUDE" \
  ${TARGET:+--target "$TARGET"} $DRY || exit 1

EXT="${TARGET:-$HOME_DIR/Library/Application Support/Glance}/extension"
if [ -z "$DRY" ] && command -v pbcopy >/dev/null; then printf '%s' "$EXT" | pbcopy; fi
echo
echo "Done. Last step, in Chrome (or Edge):"
echo "  1. Open chrome://extensions and switch on Developer mode (top right)."
echo "  2. Click \"Load unpacked\", press Cmd+Shift+G, paste this path (it is on your clipboard), press Return, then Select:"
echo "     $EXT"
echo "  3. The Glance setup page opens and checks everything."
echo "Already had Glance? Click its reload icon in chrome://extensions instead."
