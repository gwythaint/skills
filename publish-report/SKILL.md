---
name: publish-report
description: >
  Turn finished work (an investigation, test results, a build/trace analysis,
  a design proposal, a status update, a comparison) into a single
  self-contained HTML report page, optionally with a matching PDF, and publish
  it so other people can open it from a link. Use whenever a write-up is meant for someone other than the
  current user (a team, a manager, a reviewer, a customer, a channel or a
  meeting), when the user asks for a "report", "write-up", "summary page",
  "HTML page", "PDF report", "something I can share", or when a result would be clearer as
  a page than as terminal text. Do NOT use for advice the user will act on
  immediately in their own code, or for docs that belong in the repository.
---

# Publish a report

Kiro has no built-in hosted-artifact tool, so this skill does the job of one:
**write one self-contained `.html` page, check it, save it into the user's
reports directory, and hand back its URL on the local web server that serves
that directory.** The page must look deliberate, read well on a phone and in
dark mode, and survive being forwarded as a single file.

Two settings, both user-configurable (see *Configuration* below):

- `reports_dir` — the folder reports are saved to (default `~/artifacts`). Each
  report is `<reports_dir>/<slug>/index.html`; the user can open, copy, back
  up or edit these files directly.
- `base_url` — the URL that serves `reports_dir` (default
  `http://127.0.0.1:8765/`). Links are `<base_url><slug>/`; the gallery of all
  reports is `<base_url>`.

Files in this skill (paths relative to this SKILL.md):

| File | Purpose |
|---|---|
| `assets/report-template.html` | Starting page: theme tokens, light/dark, components |
| `references/design.md` | Design contract and component guidance — read before writing |
| `scripts/check_report.py` | Lints a page against the contract (run before every publish) |
| `scripts/publish_report.py` | Saves the page into `reports_dir`, rebuilds the gallery, prints the URL |
| `scripts/report_pdf.py` | Prints a page to PDF with headless Chromium (`<details>` expanded) |
| `scripts/serve_reports.py` | Starts/stops/checks the local web server for `reports_dir` |
| `scripts/report_config.py` | Shared config loader (files → env → flags) |
| `config.json` | Per-install settings, e.g. `author` (not in git; copy `config.example.json`) |

## When to publish vs. when to just answer

- **Publish** when the work is for other readers (named or implied: "for the
  team", "to send to X", "for the review", "post in #channel"), or the user
  asks for a report/page, or the result is long, tabular or visual enough that
  a page beats scrollback. A question phrased casually ("can you write up the
  findings?") still gets published.
- **Answer in chat, offer the page in one line** when the user only asked for
  your verdict ("should we ship this?") and named no other reader.
- **Don't publish** quick fixes, code advice, or docs that belong in the repo.

## Workflow

### 1. Gather and verify the content first

A report distributes claims. Only include numbers, logs and conclusions you
actually observed in this session (command output, files read, test runs).
Mark anything inferred as inferred. Never fabricate data to fill a chart.

### 2. Plan the page (30 seconds, not a survey)

- **Reader and the one decision/insight** they should leave with → that is the
  opening summary.
- **Shape**: *Summary → Key findings → Evidence → Details/Appendix* is the
  default. Put the answer first; put raw logs last and collapsed.
- **Title**: a name of 2–4 words ("Boot Latency Regression", "Q3 Lab
  Utilisation"), never "Report: …" or "… explainer". The one-sentence
  description goes in `<meta name="description">`.

### 3. Write the page

1. Read `references/design.md`.
2. Copy the template to a working draft — never edit the template in place,
   and don't draft directly inside `reports_dir` (half-written pages would be
   live):
   ```bash
   mkdir -p ./reports/<slug> && cp <skill>/assets/report-template.html ./reports/<slug>/index.html
   ```
3. Replace the placeholder content. Keep the `:root` tokens and the two
   dark-mode blocks; restyle through the tokens, not hard-coded colours.
   - **Author**: use the configured `author` value **verbatim** — read it with
     `python3 <skill>/scripts/publish_report.py --config`. Don't take a name
     from git, the environment or the conversation, and don't append anything
     (no "(with Claude Code)", no tool or model name). If `author` is empty,
     ask the user what the byline should say, save it to `<skill>/config.json`
     (see *Configuration*), then use it.
4. Hard rules (the checker enforces most of them):
   - **One file.** CSS and JS inline. Images as inline SVG or `data:` URIs.
   - **Skeleton optional.** A page may be a full document or a fragment
     (`<title>`, `<style>`, markup, `<script>`, no doctype/`<html>`/`<head>`/
     `<body>`). Publishing adds whatever is missing, as a hosted artifact
     publish would: doctype, `<html lang="en">`, `<head>` with charset and
     viewport, a `<title>` from the first `<h1>` if there is none, and
     `<body>`; `<title>`/`<meta>`/`<link>` in a fragment move into `<head>`.
     The checker checks the page in that published form (`--raw` to skip).
   - **External scripts** only from `cdnjs.cloudflare.com`,
     `cdn.jsdelivr.net/npm/`, `unpkg.com`, `cdn.tailwindcss.com` or
     `code.jquery.com`, with an **exact pinned version**
     (`chart.js@4.4.1`, never `chart.js` or `@4`). Stylesheets only from
     Google Fonts. Prefer no dependencies at all.
   - **≤ 16 MB** total, including `data:` URIs.
   - **Phone width works**: 16px side gutter, no horizontal page scroll;
     wide tables scroll inside their own wrapper.
   - **Dark mode**: tokens redefined under
     `@media (prefers-color-scheme: dark)` guarded by
     `:root:not([data-theme="light"])`, and again under
     `:root[data-theme="dark"]`; `body` has an explicit background.
   - `localStorage` only for per-viewer conveniences (a remembered tab), every
     access wrapped in `try/catch`, and the page must render without it.
   - **No secrets**: no tokens, passwords, internal hostnames/IPs or customer
     data unless the user explicitly said this audience may see them.
5. Charts: hand-written inline SVG for simple bars/lines; a pinned Chart.js
   for anything interactive. Label axes and units; colour with the tokens.

### 4. Check

```bash
python3 <skill>/scripts/check_report.py ./reports/<slug>/index.html
```

Fix every `ERROR`. Fix `WARN`s unless there is a stated reason not to. Then
open it once locally (`xdg-open ./reports/<slug>/index.html`) if a display is
available, or at least re-read the HTML top to bottom.

### 5. Publish

```bash
python3 <skill>/scripts/publish_report.py ./reports/<slug>/index.html \
    --slug <slug> [--description "..."]
```

What it does: re-runs the checker (refuses on errors), writes
`<reports_dir>/<slug>/index.html` and `meta.json` atomically, rebuilds the
gallery `<reports_dir>/index.html`, makes sure the server is answering at
`base_url` (starting the built-in one if `manage_server` is true), and prints
the URL.

- **PDF**: add `--pdf` when the user asks for a PDF, or the report will be
  emailed, attached, printed or archived. It is saved next to the page as
  `<reports_dir>/<slug>/<slug>.pdf`, served at `<base_url><slug>/<slug>.pdf`
  and linked from the gallery. The PDF is printed in the light theme with
  **every `<details>` block expanded**, so collapsed evidence appears in full,
  and scripts get `pdf_wait_ms` to draw charts first. Anything only reachable
  by interaction (tabs, hover tooltips, toggles) won't show, so keep key
  content visible without it. Re-publishing without `--pdf` deletes the old
  PDF so it can't go stale. To preview a draft's PDF before publishing:
  `python3 <skill>/scripts/report_pdf.py ./reports/<slug>/index.html -o /tmp/draft.pdf`.
  If no browser is found or printing fails, the publish stops; say so,
  quote the error, and offer to publish without `--pdf`.
  **Make PDFs only with `--pdf` or `report_pdf.py`** — never by running
  `chromium --print-to-pdf` (or any other converter) yourself: a direct print
  leaves `<details>` collapsed, ignores `pdf_page_size`, and isn't linked
  from the gallery.
- **Gallery**: each report row shows its title with `html` and `pdf` links
  (`pdf` whenever the report folder holds a PDF). `--rebuild-gallery`
  regenerates it; `--pdf-missing` makes `<slug>.pdf` for every report that
  has none, records it in `meta.json` and rebuilds the gallery.
- Same `--slug` ⇒ same file and URL: re-publishing updates the report in
  place. Use a new slug only when the user wants a separate report. Before
  reusing a slug you didn't create in this session, `--list` and confirm you
  aren't overwriting someone else's report.
- If the URL doesn't load (server failed to start, port taken, external server
  down), say so plainly, quote the error, and still give the saved file path.
- If `bind` is `0.0.0.0` (shared on the network), anyone who can reach the
  host can read every report — keep that in mind for sensitive content.

## Configuration

Precedence, later wins: defaults → `<skill>/config.json` (next to this
SKILL.md) → `~/.config/publish-report/config.json` → env vars → `--dir` /
`--url` flags. Both files take the same keys; `<skill>/config.json` is
git-ignored, and `config.example.json` is its starting point. Show the
effective values with `publish_report.py --config`.

```json
{
  "author": "Jane Doe",
  "reports_dir": "~/artifacts",
  "base_url": "http://127.0.0.1:8765/",
  "bind": "",
  "manage_server": true
}
```

| Key | Env var | Meaning |
|---|---|---|
| `author` | `PUBLISH_REPORT_AUTHOR` | Byline for the header's Author item, used verbatim; empty = ask the user and save it |
| `reports_dir` | `PUBLISH_REPORT_DIR` | Folder reports are saved to (`~` and `$VARS` expanded) |
| `base_url` | `PUBLISH_REPORT_URL` | URL serving that folder; a path prefix (`http://host:8080/reports/`) is fine |
| `pdf` | `PUBLISH_REPORT_PDF` | `true`: every publish also makes the PDF (`--no-pdf` to skip one) |
| `pdf_browser` | `PUBLISH_REPORT_BROWSER` | Chromium/Chrome/Edge used for PDFs; empty = auto-detect (`report_pdf.py --which`) |
| `pdf_page_size` | | CSS `@page` size: `Letter` (default), `A4`, `Letter landscape` |
| `pdf_wait_ms` | | Time the page's scripts get to render before printing (default 5000) |
| `bind` | `PUBLISH_REPORT_BIND` | Built-in server's listen address; empty = host of `base_url`; `0.0.0.0` = LAN |
| `manage_server` | `PUBLISH_REPORT_MANAGE_SERVER` | `true`: start the built-in server on demand. `false`: an existing server (nginx, Apache, caddy, `~/public_html`) already serves `reports_dir` at `base_url` |

When the user first asks to set this up, or a publish shows the defaults are
wrong for them, ask where they want reports kept and what URL serves them,
write the config file, and run `serve_reports.py status`.

Server control (built-in, Python stdlib, static files only, no directory
listings, `no-cache` headers):

```bash
python3 <skill>/scripts/serve_reports.py start|status|stop|run
```

`run` stays in the foreground — use it for a `systemd --user` unit so the
server survives reboots:

```ini
# ~/.config/systemd/user/publish-report.service
[Service]
ExecStart=/usr/bin/python3 <skill>/scripts/serve_reports.py run
Restart=on-failure
[Install]
WantedBy=default.target
```

### 6. Hand back

Reply with **one line saying what the report concludes and the URL** (plus
the PDF link if you made one). Don't
paste the report body into chat. If the user said it will be posted somewhere
(Slack, email, MR description), also give a 2–3 line ready-to-paste blurb with
the link.

## Updating an existing report

Edit the same source file, re-run the checker, re-publish with the same slug.
If you don't have the source anymore, copy the published page out
(`publish_report.py --fetch <slug>`) and build on that copy rather than
rewriting from memory — the user may have edited the file in `reports_dir`
by hand, so always start from what is there now.

## Never publish

- Pages imitating a real organisation's or person's branding, or presented as
  an official record that it isn't.
- Fabricated logs, results, receipts or reviews presented as genuine.
- Forms that collect credentials or payment details.
- Files you did not write without reading them in full first.
