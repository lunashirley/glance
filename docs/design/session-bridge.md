# Design notes: Send to session

Send a note about part of a page from the Glance panel into a Claude Code project, so the session working on that app can act on it with the screenshot and the element's details in hand. The how-to is in the [README](../../README.md#send-a-note-to-claude-code).

## Use case

You review an app in Chrome while a Claude Code session builds it. You select an area and write "this button should be primary" or "the total is wrong here", and the session gets the note, the screenshots and the page details.

## Constraint

The Claude Code CLI has no way to push a message into a running session. So the design is an inbox in the project, a pull from the session, and a hook that tells the session when notes are waiting. The session reacts at your next message there, not by itself.

## Flow

1. The panel's **Send to session** button opens a small form: a project picker and a comment box.
2. **Project picker:** Claude Code projects active in the last 7 days, newest first. The helper reads the `cwd` of the latest transcript in each `~/.claude/projects/*` folder instead of decoding folder names. On a `localhost:<port>` page, the project whose dev config uses that port (`package.json` scripts, `.claude/launch.json`, `vite.config.*`) comes first. The last pick per site is remembered in `chrome.storage.local`.
3. The helper writes into `<project>/.glance/inbox/`:
   - `<yyyymmdd-hhmmss>-<slug>.md`: your comment first, as the instruction, then the page address (no query string), the area's container path, a CSS selector and trimmed outer HTML (2 KB cap, scripts removed) of the element at the area's center, the field list, the text in the area, viewport size and time. Everything taken from the page sits in a fenced block headed as untrusted page data.
   - `<same>.png`: the area with field labels; `<same>-page.jpg`: the whole visible page with the area outlined.
   - A batch review (several spots) has `<same>-pin1.png`, `<same>-pin2.png`... instead of `<same>.png`, and its page shot outlines and numbers every spot. The `-pin` infix keeps them apart from a later note whose name got a `-2` suffix. The note lists the comments as a numbered list under `## Comment` and gives each spot its own fenced page-data block.
   - `.glance/.gitignore` containing `*`, so no repo file changes and nothing gets committed by accident.
4. The panel confirms "Sent to <project>".

## Session side

- `host/glance_mcp.py` is a stdio MCP server in the Python standard library only (hand-written JSON-RPC: `initialize`, `tools/list`, `tools/call`). Its tools:
  - `glance_inbox`: waiting notes in the current project (first line of each comment, address, time);
  - `glance_read(id)`: the note's markdown plus both images;
  - `glance_done(id)`: moves the note and its images to `.glance/done/`.

  The project is the server's working directory, since Claude Code starts MCP servers in the project.
- A `UserPromptSubmit` hook runs `host/glance_hook.py`. When `$CLAUDE_PROJECT_DIR/.glance/inbox` has notes it prints one line ("2 new Glance notes; read them with glance_inbox"), otherwise nothing. It must stay under about 100 ms.
- The setup page's switch registers both: `claude mcp add --scope user glance -- <python> <path>/glance_mcp.py`, and the hook entry merged into `~/.claude/settings.json` (merged, never overwritten). This changes the user's global Claude Code config, so the page shows the exact change first. Switching it off, or uninstalling, removes both.

## Helper

- `claude -p` starts lazily, on the first question or a `warm` message the chat panel sends when it opens, so one-shot requests never start Claude.
- One-shot messages over `chrome.runtime.sendNativeMessage`: `{type: "projects", origin}` returns the picker list; `{type: "send", project, note, images}` writes the files and returns the note's path. The helper checks that `project` is one of the listed folders before writing anything.

## Security

Notes carry page content into a session that can run tools. So: nothing is sent without your click; page content is fenced and labelled as data, and only your comment is an instruction; the MCP tool descriptions say the same. It is meant for your own apps, not arbitrary sites. The chat itself still runs with no tools.

## Checks

- From `dev/harness.html`, Send writes a note into a scratch project, and the picker lists real projects.
- `dev/session_smoke.py`: a real `claude -p` run in a throwaway project with the MCP server configured lists the note and reads it, images included.
- The hook prints its line when notes wait and nothing when the inbox is empty.

## Out of scope

Waking an idle session by itself, fields inside embedded frames, and sending to claude.ai chats.
