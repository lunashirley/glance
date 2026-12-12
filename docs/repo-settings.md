# Publishing to GitHub

The commands that create and dress the public repo. Run them from the repo folder, in order, once the README and media look right.

## 1. Create the repo and push `main`

```powershell
gh repo create lunashirley/glance --public --source . --remote origin --push --description "Bring your Claude wherever you work. Right-drag over any part of a web page to ask Claude about it: explain, fill in forms with Undo, copy tables, send notes to Claude Code. Chrome and Edge extension on your own Claude plan, no API key."
```

This makes the whole git history public, not only the current files.

## 2. Topics and features

```powershell
gh repo edit lunashirley/glance --add-topic chrome-extension,edge-extension,browser-extension,claude,claude-code,anthropic,claude-ai,ai-assistant,llm,form-filling,ui-feedback,mcp,native-messaging,productivity --enable-wiki=false --enable-projects=false
```

## Update the live repo's description and topics

The repo already exists, so steps 1 and 2 above are for a fresh copy. To bring the live one up to date with the README (not run yet):

```powershell
gh repo edit lunashirley/glance --description "Bring your Claude wherever you work. Right-drag over any part of a web page to ask Claude about it: explain, fill in forms with Undo, copy tables, send notes to Claude Code. Chrome and Edge extension on your own Claude plan, no API key."
```

```powershell
gh repo edit lunashirley/glance --add-topic browser-extension,anthropic,claude-ai,llm,ui-feedback,mcp
```

The description repeats the README's first lines on purpose: search engines and AI assistants weigh the repo description and the README opening most. Topics are what GitHub's topic pages and search filter on; keep them under 20.

## 3. Social preview (by hand)

GitHub has no command for this. Open the repo on github.com, **Settings**, **General**, **Social preview**, **Edit**, and upload `docs/media/social-preview.png` (1280x640).

## 4. Check

```powershell
gh repo view lunashirley/glance --web
```

The README should show the demo GIF and four screenshots, and the sidebar the description and topics.

## Media

`docs/media/` holds the README images. They are captured from `docs/media/demo.html`, a made-up app with fake data that loads the real extension files through a fake Chrome API. To redo them after a UI change:

```powershell
pip install playwright pillow
python dev/harness_server.py
```

Then, in a second terminal (ffmpeg must be on PATH):

```powershell
python tools/media/capture.py
```

## Publishing an update

Glance stays at version 0.1.0 until the owner decides otherwise. To publish changes:

```powershell
git branch backup-$(Get-Date -Format yyyyMMdd-HHmm) main
git checkout --orphan clean; git commit -m "Glance v0.1.0"; git branch -M clean main
git push --force origin main
python tools/package.py
Copy-Item dist\Glance-0.1.0.zip dist\Glance.zip
gh release delete v0.1.0 --cleanup-tag --yes
gh release create v0.1.0 dist\Glance.zip --title "Glance 0.1.0" --notes-file <notes>
```

The asset must be named `Glance.zip`: the README's download link and the one-line installers point at `releases/latest/download/Glance.zip`.
