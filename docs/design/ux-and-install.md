# Design notes: in-page UX and install

How Glance behaves on the page and how it installs, with the reasons behind each choice. The user-facing description is in the [README](../../README.md).

## Goals

- Use should feel seamless: few clicks, no confirmations for things the user already asked for.
- Install should be easy for people who don't write code, on Windows and macOS.
- Page content is untrusted. The chat never gets tools, and nothing leaves the page or acts on it without the user's own click or request.

## In-page UX

### Filling without a confirmation step

- **Applies at once** when a reply carries a `glance-fill` block and the user asked for a fill: the Fill in chip, or a typed request that matches `fill`, `complete the form`, Czech `vyplň`/`vyplnit` or Japanese `入力`, or starts with a command verb (`enter`, `type`, `write`, `put`, `set`, `change`, Czech `napiš`, `zadej`, `doplň`...).
- A command verb ending in `?` doesn't count: "enter my name?" is a question, not a request.
- **A typed request may overwrite**: the user named what goes where, so asking again was friction. The Filled card shows `(was ...)` and Undo restores it.
- **The chip falls back to the Apply card** when any value would overwrite non-empty text or change a checkbox the user already set, since "Fill in the fields" is generic and Claude's guess could replace the user's input. The card lists the values and is one click.
- **Undo:**
  - each field is snapshotted first (value, or checked / aria-checked state);
  - a result row lists the values actually written and ends with Undo;
  - Undo restores the snapshot through the same setter path, so frameworks see the change;
  - it stays available until the next fill or until the panel closes, and filled fields keep a gold outline until then.
- Skipped fields (disconnected, or unknown ids) are reported in the same row.
- Glance never clicks, presses Enter or submits. Password, file and `cc-*` autocomplete fields are never collected.
- The harness covers a React-controlled input and an input that saves on every keystroke, and counts network calls on fill and on Undo.

### The panel

- **Fields refresh every turn.** Before each follow-up the area is scanned again. If fields or values changed, the message gets a "Fields now:" list and the id map is updated, so fill ids always point at live elements.
- **Instant panel.** The panel mounts at once in a "Capturing..." state; the screenshot is attached when it arrives. The first question waits for it for at most 1.5 s.
- **Compact thumbnail**, at most 56 px tall; click to expand.
- **Placement.** The side with the most free space that fits, never covering the area. If nothing fits, dock bottom-right. After a fill, move if the panel covers a filled field.
- **A new drag keeps the conversation.** With a panel open, a new drag replaces the area (thumbnail, fields, ids) and keeps the transcript and the same Claude conversation. The next message resends the full context for the new area, introduced with "New area:". Only × closes the chat.
- **Chips follow the content:** Explain always; Fill in when there are fields; Copy as table for a table; Summarize for text over 600 characters. Copy text and Send to session are icon buttons in the header.

### Prompts behind the chips

| Chip | Prompt |
|---|---|
| Explain | Summarize what this is in one line, then list only things I could miss (costs, limits, deadlines, catches). Skip the obvious. |
| Fill in | Fill in the fields in this selection. |
| Summarize | Summarize this in three lines at most. |
| Copy as table | Turn this into a markdown table I can copy. |

### Control states

- **Stop** while answering closes the port, so the helper ends `claude` and no more usage is spent. The panel reconnects and marks the answer "Stopped". The next question resends the full context, because Claude no longer remembers earlier turns, and the row says so.
- **Retry** after an error resends the last question.
- **Reconnect** after a lost connection opens a new port; the next question resends the full context.
- The busy state must never stick.

### Dark pages

The panel turns dark when the page is dark (computed background at the area's center, walking up to the first non-transparent background, luminance below 0.35) or the system prefers dark. The dark palette leads with gold: background `#1B1E24`, text `#ECEAE6`, gold `#B0893C` for primary actions with dark text.

### Accessibility

- The panel is `role="dialog"` with `aria-label="Glance"`; the log is `aria-live="polite"`.
- Icon buttons have labels. Text is at least 12 px with contrast of at least 4.5:1, and the focus ring is gold.
- On close, focus returns to the element that had it before.

### Select mode

The toolbar button and Alt+Shift+G send `{type: "glance-arm"}` to the tab. In select mode the cursor is a crosshair, a pill says "Drag over an area · Esc to cancel", the next plain left-drag selects, and Esc cancels. A second arm while armed cancels, so the toolbar button toggles.

## Install

- **Native host name stays `com.luna.glance`.** Renaming it would break existing installs for no visible gain.
- **Stable location.** The installer copies the helper to a per-user folder (`%LOCALAPPDATA%\Glance` on Windows, `~/Library/Application Support/Glance` on macOS), so deleting the download breaks nothing. It registers the helper for Chrome and Edge. The MCP server and hook paths point at that copy.
- **Prerequisites, explained plainly, with no raw errors:**
  - Windows needs a real Python 3.9 or later; the Microsoft Store stub doesn't count. If none is found, the installer stops and points to python.org with the "Add python.exe to PATH" box to tick. It doesn't install Python itself.
  - macOS uses `/usr/bin/python3`.
  - Both check that `claude --version` works, and stop with a link to the Claude Code install page if it doesn't.
- **Installers.** Windows gets a double-click `Install Glance.cmd` (PowerShell with `-ExecutionPolicy Bypass`) and `Uninstall Glance.cmd`; the README covers SmartScreen and "Unblock", since downloaded zips carry the mark of the web. macOS gets `install.sh`, run from Terminal, which avoids the exec-bit and Gatekeeper problems of `.command` files. It is labelled untested beta.
- **Setup page** (`extension/welcome.html`), opened on install and as the options page, runs three live checks, each with its fix:
  - the helper answers (a `doctor` message);
  - the Claude CLI is found, with its version;
  - Claude answers: Test Claude makes one tiny `claude -p` call on haiku, only when clicked, so opening the page spends nothing.

  It also holds the Send to session switch, which shows the exact config change before making it.
- **background.js.** Errors point to the setup page. The toolbar button and Alt+Shift+G arm select mode. First install opens the setup page.
- **manifest.json** keeps its `key`, so the extension ID never changes.
- **Packaging.** `tools/package.py` builds `dist/Glance-<version>.zip` with the extension, helper, installers and a short install readme.
- **Testing.** Windows end to end with a dry-run, temp-location mode that leaves the registry and Claude Code config alone (`tools/install_smoke.py`). macOS can't be tested here, so that installer stays small.

## Not built

- **Chrome Web Store.** It would remove the Developer mode step, but needs a developer account, a listing and review. Glance is distributed from GitHub instead.
- Brave and Chromium registration.
- A saved personal profile for one-click "fill with my details", since it would store personal data.
- "Select a larger area".
- Fields inside embedded frames.
- A compiled helper instead of Python.
