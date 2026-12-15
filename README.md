<p align="center">
  <img src="extension/icons/glance-128.png" width="96" height="96" alt="Glance logo: a gold dot inside white selection corners on navy">
</p>

<h1 align="center">Glance</h1>

<p align="center"><b>Bring your Claude wherever you work.</b><br>
Right-drag over any part of a web page and ask Claude about exactly that.</p>

<p align="center">
  <a href="https://github.com/lunashirley/glance/releases/latest"><img src="https://img.shields.io/github/v/release/lunashirley/glance?label=release" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/lunashirley/glance" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://github.com/lunashirley/glance/releases/latest/download/Glance.zip"><b>Download</b></a> ·
  <a href="#install-glance-in-chrome-or-edge">Install</a> ·
  <a href="#how-to-use-glance">How to use it</a> ·
  <a href="#privacy-and-safety">Privacy and safety</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center">
  <img src="docs/media/demo.gif" width="880" alt="Glance demo: right-dragging a box over a client form in Chrome, typing one sentence, the six fields filling in with a list of what was written, then Undo clearing them">
</p>

Claude is brilliant in a chat window. Most of your day isn't in one. It's in a pricing page with three asterisks, a form with forty fields, a dashboard number nobody can explain, the app your team is building. Glance brings your Claude to all of them. Hold the right mouse button, drag over the part you mean, and a small panel opens beside it that already knows what you're looking at.

**Glance is a free, open-source Chrome and Edge extension that lets you select any part of a web page and ask Claude about it.** It explains what you see, fills in forms with Undo, copies content as clean text or tables, and sends notes with screenshots to a Claude Code session. It runs on your own Claude plan through Claude Code on your computer: no API key, no extra account, no Glance server.

## Why I built it

I use Claude every day, and I frequently ask about something already on my screen. Elements, context for number, data sources, etc. what sucks is explaining the context - and that's why I built a tiny tool for myself.

I use it for two things:

- **Feedback on what I'm building.** I click through my app, drag over whatever is off, write one line ("make Export a real button") and send it to the Claude Code session working on that project. The note arrives with screenshots, the element's CSS selector and its HTML, and the session picks it up at my next message.
- **Daily work.** On a pricing page I ask what the catch is. On a long form I say "fill this in", and it types the values, lists what it wrote and gives me Undo. A table comes out as clean markdown.

Built with Claude Code to solve my pain, but even if it's still rough, it may smoothen your daily annoyances a bit.

## Bring your Claude wherever you work

No copy and paste, and no explaining where you are. A few everyday moments:

- **A confusing pricing page.** Select the plan table and press **Explain**. You get the yearly total, the renewal date and the overage price: the parts that are easy to miss.
- **A long form.** Say in one sentence what goes where. Glance fills the fields, lists what it wrote, and one click on **Undo** puts it all back. It never presses submit.
- **A dashboard number.** Drag over the chart and ask what it actually shows. Claude reads the labels from the page and the shape from a screenshot.
- **Your own app, mid-build.** Select the part that's wrong, write what should change, and send it with screenshots to the Claude Code session building it.

### How Glance uses your context

- **The area you select:** its text, form fields, tables and a screenshot.
- **The page around it:** the title, address, main headings and a smaller screenshot of the visible page, so Claude knows where you are.
- **Your own Claude plan:** Glance talks to Claude through Claude Code, signed in as you, with the same plan limits as your Claude Code sessions.
- **Your Claude Code sessions:** a note you send lands in the project you pick, ready for the session working on it.

Glance reads a page only when you drag over it, and sends nothing to Claude until you ask. It never reads your other tabs and has no access to your browsing history.

## What Glance does

### Explains the fine print on any page

Ask anything, or press **Explain** for a one-line summary plus the things that are easy to miss: costs, limits, deadlines, catches.

![Glance panel beside a plan upgrade page, pointing out the yearly charge, the auto-renewal date and the overage price](docs/media/explain.png)

### Fills in web forms, with Undo

Say what should go where, in your own words, or ask for test data. Glance types them in at once and lists what it wrote. **Undo** puts everything back. It never clicks buttons or submits. The Fill in button asks before replacing anything you already typed; when you say what to put where yourself, it just does it.

![A client form filled in by Glance from one typed sentence, with a Filled 6 fields card listing the values and an Undo button](docs/media/fill.png)

### Copies clean text and tables

The header's copy button takes the text in your selection without the page clutter. On a table, **Copy as table** asks Claude for a markdown version, with a **Copy** button, ready for a doc or a chat.

### Sends UI feedback to Claude Code, with screenshots

Reviewing an app while Claude Code builds it? Select the part that's wrong, write what should change and press **Send**. Found more? While the note is open, every new right-drag or **Alt + right-click** adds a numbered spot with its own comment, and one **Send** sends them all. The note lands in that project with screenshots and the page details, and the session picks it up at your next message.

On a React or Vue development build it also names the component and its source file (with the line on React 18), so the session goes straight to the right code. Production sites simply get the page details.

![Send to session in the Glance panel: three numbered spots on an invoices page (the toolbar, an Overdue badge and an amount), the session that serves the page selected, one comment row per spot and a Send 3 spots button](docs/media/session.png)

### Fits in on dark pages

On a dark page or with a dark system theme, the panel turns dark too.

![Glance in dark mode beside a weekly signups chart, explaining the trend](docs/media/dark.png)

## Install Glance in Chrome or Edge

### Before you start

- **Claude Code**, installed and signed in with your own Claude account. [Install it](https://code.claude.com/docs/en/setup), then run `claude` once in a terminal. Glance uses that plan; there is no API key.
- **Chrome or Edge** with **Developer mode** allowed. Some company-managed browsers block it: if the switch is missing in `chrome://extensions`, ask your IT team.
- **Windows:** Python 3.9 or later from [python.org](https://www.python.org/downloads/windows/), with **Add python.exe to PATH** ticked. The Microsoft Store shortcut doesn't count.
- **Mac:** nothing extra. Glance uses the Python that comes with macOS.

### Install with one command

Windows, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/lunashirley/glance/main/get.ps1 | iex
```

Mac, in Terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/lunashirley/glance/main/get.sh | bash
```

Each downloads the latest release to a temp folder, runs the installer from it, and deletes the download. They are short, so read [`get.ps1`](get.ps1) or [`get.sh`](get.sh) first if you like. Then load the extension: in Chrome, open `chrome://extensions`, switch on **Developer mode**, click **Load unpacked**, and paste the folder path the installer printed and put on your clipboard.

### Or install from the zip

**[Download Glance.zip](https://github.com/lunashirley/glance/releases/latest/download/Glance.zip)** (about 50 KB, always the latest version). Earlier versions are on the [Releases](https://github.com/lunashirley/glance/releases) page.

#### Windows

1. Right-click the zip, choose **Extract All**, and open the folder.
2. Double-click **Install Glance**. Windows may ask first, because the file came from the internet:
   - on "Windows protected your PC", click **More info**, then **Run anyway**;
   - on "Do you want to run this file?", click **Run**;
   - if it still won't start, right-click the zip, choose **Properties**, tick **Unblock**, and extract it again.
3. In Chrome, open `chrome://extensions`, switch on **Developer mode**, click **Load unpacked**, and paste the folder path the installer put on your clipboard (`%LOCALAPPDATA%\Glance\extension`).

#### Mac (beta)

1. Double-click the zip to unpack it.
2. Open Terminal, type `bash ` (with a space at the end), drag `install.sh` into the window, and press Return.
3. In Chrome, open `chrome://extensions`, switch on **Developer mode** and click **Load unpacked**. Press Cmd+Shift+G, paste the path from your clipboard (`~/Library/Application Support/Glance/extension`), press Return, then **Select**.

### Check it works

The **Glance setup** page opens by itself and checks the helper and Claude Code. **Test Claude** sends one tiny message, and only when you click it. To open the page again later, right-click the Glance toolbar button and choose **Options**.

The installer copies Glance into a folder of its own (`%LOCALAPPDATA%\Glance`, or `~/Library/Application Support/Glance` on a Mac) and registers it with Chrome and Edge, so you can delete the download afterwards. It doesn't change your Claude Code settings.

**Update:** run the one-line command again (or download the latest zip and run its installer), then press the reload icon on Glance in `chrome://extensions`.

**Uninstall:** run **Uninstall Glance** (Windows) or `bash install.sh --uninstall` (Mac) from the zip, or one of these, then remove the extension in `chrome://extensions`.

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/lunashirley/glance/main/get.ps1))) -Uninstall
```

```bash
curl -fsSL https://raw.githubusercontent.com/lunashirley/glance/main/get.sh | bash -s -- --uninstall
```

Notes you already sent stay in each project's `.glance` folder.

## How to use Glance

- **Select an area:** hold the right mouse button and drag. A plain right-click still opens the normal menu.
- **Or use the toolbar:** click the Glance button or press **Alt+Shift+G**, and the cursor becomes a crosshair; drag with the left button. **Esc** cancels.
- **Pick one element:** hold **Alt** (Option on a Mac) and the element under the pointer gets an outline and a label in plain words ("Plan dropdown", "Save settings button"); **Alt + right-click** selects exactly that element. A plain right-click still opens the normal menu. In select mode (toolbar or Alt+Shift+G), hovering outlines elements and a plain click picks one.
- **Highlight text first** to point at exact words, for example a typo: select the text, then pick the element or drag over the area around it. The panel says "Quoting ..." and Glance passes the text to Claude exactly.
- **The panel** opens at once beside the area, never on top of it. The thumbnail at the top is what Claude sees, next to the nearest heading and the number of fields; click it to enlarge. Fields get red labels (f1, f2...) so you and Claude can refer to them. Drag the header to move the panel and any edge or corner to resize it; Glance keeps that size on every page until you double-click an edge.
- **Buttons follow what you selected:** **Explain** always, **Fill in** when there are fields, **Copy as table** for a table, **Summarize** for long text. The header has buttons to copy the text in the area, send a note to Claude Code, and close.
- **Ask anything else**, for example "make this a markdown table" or "what's the catch?". **Copy reply** copies an answer, and code in replies has its own **Copy** button.
- **Keep going:** drag a new area while the panel is open to continue the same chat about it. Only **×** closes the panel and ends the chat.
- **Stop, Retry, Reconnect:** while Claude answers, the send button becomes **Stop**, which ends that answer without using more of your plan. Claude then forgets earlier turns, so your next message sends the area again. Errors offer **Retry**, and a lost connection offers **Reconnect**.

### Filling forms

- When you ask for it (the Fill in button, typing "fill", "complete the form", "vyplň" or "入力", or a command such as "put my name in", "enter 42" or "napiš ..."), Glance types the values in at once and shows a "Filled N fields" card listing what it wrote, with **Undo**.
- Undo works until the next fill or until you close the panel. Filled fields keep a gold outline until then.
- A typed request replaces what's there too, and the card shows the old value next to the new one. The Fill in button instead shows an **Apply** card first if a value would replace text in a field or change a checkbox or dropdown you set. A question ("what should I enter here?") also gets the card.
- Glance never clicks buttons, presses Enter or submits. Password, file and payment card fields are left out of what it reads and are never filled.
- It fills text fields, text areas, dropdowns, checkboxes, rich text editors (text goes in at the cursor and existing content stays), switches and toggles, and fields inside web components.
- Custom dropdowns built from plain page elements are left to you; Claude tells you what to pick.
- It can't see fields inside embedded frames (some editors and embedded forms) or canvas apps like Google Docs and Sheets.

### Send a note to Claude Code

For reviewing an app while a Claude Code session builds it. Switch it on first in the setup page (it shows the exact change it makes to your Claude Code settings before making it).

1. Select the area and press the **Send to session** icon in the panel header.
2. Pick the session. The list shows one line per Claude Code project used in the last 7 days: its latest session's title, then the project and how long ago. On a `localhost` page, the project that serves it comes first, marked "serves this page". Glance remembers your last pick for each site, and a filter box appears when the list is long.
3. Write what should change. To review several things at once, keep going on the page: each right-drag or Alt + right-click adds a numbered spot, marked on the page, with its own one-line comment in the panel next to what it points at ("Save settings button"); **×** drops one. With several spots the session list folds to the chosen session (**Change** opens it again). Up to 10 spots go in one note.
4. Press **Send** (or Enter; Shift+Enter adds a new line). The panel says "Sent to <session>".
5. In that project's Claude Code session, send any message. The session is told notes are waiting and reads them with the screenshots. It doesn't react before your next message.

Each note goes into `<project>/.glance/inbox/`: a markdown file, a screenshot of the area with field labels (one per spot for several spots), and the whole visible page with the area or every spot outlined and numbered. The note starts with your comment (numbered, one per spot), then the page details for each: the address without its query string, where it sits, the highlighted text, a steady selector (test ids and ids first), the component and source file on development builds, a one-line computed-style summary, the trimmed HTML, the fields and the text. Handled notes move to `.glance/done/`, and `.glance` keeps itself out of git.

## Privacy and safety

- **Your own Claude plan.** Glance talks to Claude only through Claude Code on your computer, signed in with your account. There is no Glance server, no Glance account and no analytics. What you send reaches Anthropic the same way your Claude Code chats do, under your Claude account's terms, and counts against the same plan limits.
- **Only when you ask.** Glance reads a page only when you drag over it. With your first question it sends Claude the area you selected (its text, fields and a screenshot), a smaller screenshot of the whole visible page for context, and the page's title, address and main headings.
- **The chat has no tools.** The Claude behind the panel runs with no tools, no plugins and no access to your files. A web page can influence what a reply says, and the values of a fill you asked for, which you can check and Undo. Nothing more.
- **It acts only when you ask.** Values go into a page only when you asked for a fill, and the Fill in button's values that would replace your own input wait for **Apply**. Glance never clicks or submits, and leaves password, file and payment card fields out of what it reads. Anything visible on screen can still show in the screenshots, so select around what you'd rather not share. Notes go to Claude Code only when you press **Send**.
- **Send to session is off by default.** Turn it on in the setup page, which shows the exact change first. Only your comment is treated as an instruction; everything taken from the page is marked as data. It's meant for your own apps, because the receiving session can run tools.
- **Component names come from the page itself.** To name components, Glance runs a small read-only script in the page (Chrome's `scripting` permission) that looks up the framework's development data for the element you selected and returns plain text. It changes nothing on the page, and its answer is treated as page data like everything else.

## FAQ

### What is Glance?

Glance is a free, open-source (MIT) Chrome and Edge extension for asking Claude about part of a web page. You right-drag over an area, and a chat panel opens beside it with that area as context. It explains, fills in forms with Undo, copies text and tables, and sends notes to Claude Code.

### How is Glance different from Claude in Chrome?

Claude in Chrome is Anthropic's own extension: a browsing agent that can navigate, click and act on pages for you. Glance does less, on purpose. It sees only the area you select, its chat has no tools, and it never clicks, navigates or submits; the one thing it types is a form fill you asked for, with Undo. It also sends notes with screenshots to a Claude Code session, which suits reviewing your own app. You can use both.

For me, Claude in Chrome is good at doing things in a tab, but it works on the whole tab from a side panel, so I end up explaining which part I mean, and it's a separate chat from the Claude Code session that holds my code. Claude Code can drive Chrome too, but then it explores on its own. I want to point at the exact thing while I click around, and keep going.

### Do I need an API key?

No. Glance always uses your Claude plan through Claude Code, even if an `ANTHROPIC_API_KEY` is set on your computer. The helper removes that variable before it starts Claude.

### How much does Glance cost?

Glance itself is free and open source. It needs a Claude plan that includes Claude Code, such as Pro or Max, and each question counts against that plan's usage limits like any Claude Code chat.

### Is my data private? What does Glance send to Claude?

Glance sends nothing until you drag over an area and ask. Then it sends the area's text, fields and a screenshot, plus the page's title, address, main headings and a smaller screenshot of the visible page. It goes through Claude Code to Anthropic under your Claude account's terms. Glance has no server of its own and collects no analytics. Password, file and payment card fields are left out of what it reads, but anything visible in the selection or on the visible page can appear in the screenshots.

### Can Glance submit forms or click buttons for me?

No. It types values only when you ask for a fill, replaces what you typed only when you told it what to put there, and never clicks, presses Enter or submits. You stay the one who sends the form.

### Does it work in Edge?

Yes. The installer registers Glance for Chrome and Edge, and the extension ID is the same in both.

### Does it work on a Mac?

Yes, as a beta. The Mac installer runs on a real Mac in [CI](.github/workflows/macos-install.yml) on every installer change: install, the helper answering the way Chrome asks it, and uninstall. Using the extension in Chrome on a Mac hasn't been reported on yet, so reports from Mac users are very welcome as [issues](https://github.com/lunashirley/glance/issues).

### Which Claude model does it use?

Sonnet by default. You can change it in `config.json` in the Glance folder (the setup page shows where): `haiku` is faster and lighter on your limits, `opus` is stronger and much heavier. The change applies to the next panel you open.

### Why does it need Developer mode? Is it on the Chrome Web Store?

Not yet. Glance is installed from this repo, and Chrome only loads extensions from outside the Web Store in Developer mode.

## Troubleshooting

Start with the setup page (right-click the Glance button, **Options**, **Check again**). Each failed check says how to fix it.

| You see | Do this |
|---|---|
| The Glance button shows a red **!** | Hover over it. Browser pages (`chrome://`, the Web Store) block extensions. Tabs that were open before you installed Glance need a reload. |
| Nothing happens when you drag | Reload the tab. |
| "The Glance helper isn't installed" (the setup page opens by itself) | Run the installer again. |
| "set up for a different copy of the extension" | Run the installer again from the same download as the extension. |
| Setup page: "Helper x, extension y" | They come from different downloads. Run the installer from the extension's download. |
| Setup page: Claude Code not found or not signed in | Install it, or run `claude` in a terminal and sign in, then run the Glance installer again. |
| "Claude stopped: ..." or no reply | **Test Claude** on the setup page shows Claude's own error, and `glance.log` in the Glance folder has more. |
| "Glance was updated. Reload this page" | The extension was reloaded. Reload the tab. |
| A usage limit message | You've reached your plan's limit. Wait, or switch `model` to `haiku`. |
| A project is missing from the session list | The list shows projects with a Claude Code session in the last 7 days. Open a session there once. |
| "That project isn't in the recent ... list" | The project's last session is older than 7 days. Open a session there, then send again. |
| The session never mentions the note | Turn on **Send to session** in the setup page (after a reinstall it may say an older setup was found), then restart the session. Notes wait in `<project>/.glance/inbox/` meanwhile. |
| The session says it can't use glance tools | Approve the `glance_*` tools when Claude Code asks, or allow `mcp__glance` in that project's permissions. |
| A site's own right-drag stops working (maps, design tools) | Use the toolbar button or **Alt+Shift+G** there, which selects with the left button, or turn Glance off in `chrome://extensions` for a while. |
| Installer: "Glance needs Python" or "needs Claude Code" | Follow the numbered steps it prints, then run it again. |

Found a bug? [Open an issue](https://github.com/lunashirley/glance/issues/new?template=bug_report.md); the template asks for the lines from `glance.log` that help most.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/how-it-works-dark.svg">
  <img src="docs/media/how-it-works-light.svg" width="880" alt="How Glance works: you right-drag an area on any web page; the Glance extension reads it and takes screenshots; the Glance helper on your computer passes it to Claude on your own plan, with no tools. With Send to session, the helper instead writes your note and screenshots to the project's inbox, and your Claude Code session reads it and makes the change.">
</picture>

- `extension/scan.js` reads the area: text, fields, buttons and links, and where it sits on the page (dialog, form, nearest heading).
- `extension/content.js` draws the drag box, the element picker, the chat panel and the batch markers, and fills fields.
- `extension/code.js` finds the component and source file of the selected element on development builds: React (file and line from `_debugSource` up to React 18, the file from the debug stack on React 19) and Vue 3. Its probe runs in the page's own world through `chrome.scripting` and returns plain data.
- `extension/background.js` handles the toolbar button and Alt+Shift+G, takes the screenshots (the area with field labels, plus the whole visible page with the area or every spot outlined), runs the component probe and relays messages to the helper.
- `extension/welcome.html` is the setup page: live checks and the Send to session switch.
- `host/glance_host.py` is the helper Chrome starts for each panel. It runs one `claude -p` process per chat, started when the panel opens and ended when it closes. Chrome also starts it briefly for the project list, for writing a note and for the setup page's checks; of those, only **Test Claude** starts Claude.
- Claude runs with `--safe-mode --tools ""`: no tools, no MCP servers, no hooks and no CLAUDE.md.
- The helper removes `ANTHROPIC_API_KEY` from Claude's environment, so it always uses the subscription. `glance.log` records `apiKeySource` (`none` means subscription).
- `host/glance_mcp.py` is the MCP server sessions use: `glance_inbox`, `glance_read` (the note plus its screenshots, in spot order) and `glance_done`.
- `host/glance_hook.py` runs before each message you send in a Claude Code session (about 80 ms) and adds one line when that project has notes waiting. `host/glance_link.py` adds or removes it, together with the MCP server, for the setup page's switch.
- The extension ID is fixed at `nkpfdjojbffohedppniifkgagohlghoa` by the `key` in `extension/manifest.json`, and the helper only talks to that ID.

Design notes with the reasoning behind these choices are in [`docs/design/`](docs/design/).

### Settings

`config.json` in the Glance folder (reinstalling keeps your `model`):
- `model`: `sonnet` by default, or `haiku` or `opus`.
- `claude`: the path to the Claude Code CLI. If it moves, the helper looks in the usual places.

## Develop

The extension is plain JavaScript with no build step, and the helper is Python with no dependencies.

- Load the extension unpacked from `extension/` in your checkout. It has the same ID, so the installed helper serves it. Helper changes need the installer run again, since it copies `host/`.
- After editing extension files, press the reload icon on Glance in `chrome://extensions`, then reload the tab.
- `dev/harness.html` loads the extension with a fake Chrome API and canned replies, to check the panel without installing it. Run `python dev/harness_server.py`, open `http://127.0.0.1:8765/dev/harness.html` and right-drag over the form. Turn the real extension off first, or both open a panel.
  - Send to session there goes through the real helper; add `?project=<folder>` to pre-pick a project.
  - For scripted checks it exposes `__drag(selector)`, `__arm()` (also the button at the bottom left), `__altPick(selector)` (Alt + right-click), `__pick(selector)` (select mode click; `__pick(selector, true)` drags), `__highlight(selector, word)`, `__glanceRoot` (the panel's shadow root), `__asks`, `__saves` and `__reactState()`.
  - Questions containing "slow", "error" or "drop" exercise Stop, Retry and Reconnect.
- `dev/session_smoke.py` checks Send to session end to end with a real `claude -p` (haiku) in a throwaway project, without touching your config: a single note, then a 3-spot batch note and its images in order. It prints PASS or FAIL per step.
- `dev/host_smoke.py` talks to the real helper the way Chrome does and prints the reply.
- `tools/install_smoke.py` checks both installers without touching the registry or your Claude Code config: the Windows installer in dry-run into a temp folder, its stops when Python or Claude Code is missing, the installed helper answering, the Send to session switch in a throwaway home folder, and the macOS layout through bash with a fake home. For a manual look, `"Install Glance.cmd" -DryRun -Target <folder>` and `bash install.sh --dry-run` print the changes instead of making them.
- `.github/workflows/macos-install.yml` installs Glance on a real Mac (GitHub's `macos-latest`) with the one-line command, both from the latest release and from the commit, then `tools/mac_install_check.py` checks the files and browser manifests, asks the helper `doctor` and `projects` the way Chrome does, and checks the uninstall leaves nothing. It can't load the extension in Chrome or sign in to Claude Code.
- `tools/package.py` builds `dist/Glance-<version>.zip` with `tools/INSTALL.txt` as its "READ ME FIRST".
- `tools/media/capture.py` re-captures the images in this README from `docs/media/demo.html`, a made-up app with fake data; see [`docs/repo-settings.md`](docs/repo-settings.md).

## License

[MIT](LICENSE) © 2026 Luna Shirley
