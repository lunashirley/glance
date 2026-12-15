# Glance

Chrome extension + native-messaging helper; see README.md for the runbook and architecture.

## Stack decision

- Extension is plain JavaScript with no build step, deviating from the TypeScript default: it is three small files that Chrome loads directly, and a bundler/tsc would be the largest moving part for a part-time owner.
- Helper is Python standard library only (no dependencies).

## Rules

- Claude must keep running with `--safe-mode --tools "" --strict-mcp-config`: page content is untrusted, so the chat may never gain tools.
- Never read or reuse the subscription's OAuth token directly; only go through the `claude` CLI.
- Fill-in values are typed into the page only when the user asked for a fill: a typed request (fill wording, or a command verb not phrased as a question) applies at once even over existing values; the Fill in chip applies at once only if nothing would be overwritten; anything else waits on the Apply card. Fills are undoable and never click, press Enter or submit. Password, file and `cc-*` autocomplete fields are never collected.
- Changing the manifest `key` changes the extension ID; re-run the installer (`Install Glance.cmd` or `install.sh`) after any change to it.
- Version stays 0.1.0 until Luna says otherwise: it is the initial release. Publishing an update means one squashed public commit ("Glance v0.1.0") force-pushed to `main` and the v0.1.0 release recreated with the new `Glance.zip`; no other releases, tags or changelog. Keep `manifest.json`, `VERSION` in `host/glance_host.py` and the MCP `serverInfo` version equal (packaging checks the first two).
