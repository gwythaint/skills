# publish-report: setup, server, PDF and gallery details

Read this when setting the skill up, changing where reports go, or when a publish, the server or a PDF fails. The everyday workflow is in SKILL.md.

## Publish options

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
- **Light/dark everywhere** (`scripts/theme.py`): every page on the site,
  the gallery included, follows the system theme and has an Auto/Light/Dark selector at the
  top right of its content whose choice (`localStorage` key `report-theme`) carries across pages. Publishing themes
  the report's own page and every other `.html`/`.css` in its folder: a dark
  block the switch can't override is rewritten into the guarded form; a page
  with no dark theme gets one (matching colours for gcov line listings, the
  browser's dark rendering for unstyled pages, an inverted rendering for
  anything else). `--theme-all` does the same for the whole site, e.g. after
  copying generated pages into a report folder; it is safe to re-run.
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
| `style` | `PUBLISH_REPORT_STYLE` | Report style for a page without `<meta name="report-style">`: `classic`, `brief` (default) or `magazine` |
| `pdf` | `PUBLISH_REPORT_PDF` | `true`: every publish also makes the PDF (`--no-pdf` to skip one) |
| `pdf_browser` | `PUBLISH_REPORT_BROWSER` | Chromium/Chrome/Edge used for PDFs; empty = auto-detect (`report_pdf.py --which`). Pages with a running head (magazine style) prefer a Chromium 131+, which can draw page numbers |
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
