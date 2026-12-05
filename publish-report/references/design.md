# Report design contract

Reports are read once, quickly, often on a phone, often forwarded. Optimise
for **the reader finding the answer in ten seconds** and trusting it.

## Structure

Three styles share one stylesheet base and these rules (`<meta name="report-style">`):

- **classic** — header with a meta row (date, author, scope), a `.summary` box
  with the answer and the ask, 2–4 `.stats` tiles, then single-column sections
  whose headings are claims, then `<details>`. Best for status pages and short
  results.
- **brief** — a dense printed brief, pictured, two columns; detailed below.
- **magazine** — a feature story with a cover and parts: `references/magazine.md`.

The brief:

1. **Header** — title (2–4 words) and an italic `.byline`: who it was written
   for, the absolute date (`18 October 2026`), the author, the scope (build ID,
   branch, board, data window) and the honest caveat ("samples are small").
2. **Lede** — one paragraph with a bold run-in (`<b>X in one paragraph.</b>`):
   the conclusion, what it rests on, and what each figure shows. A
   recommendation or ask goes here, bolded.
3. **Figure** — a full-width diagram of the system, process or story
   (`references/diagrams.md`). It is the page's centrepiece, not decoration.
4. **Findings in two columns** — `.cols` blocks; headings phrased as claims
   ("Boot stalls in the PCIe probe", not "PCIe"); numbered or bulleted lists
   with bold run-in leads. Alternate blocks with further figures.
5. **Panel** — boxed close: what to do or open next, often with a small table.
6. **Details / appendix** — method, raw tables, logs, in `<details>` blocks.

Length: as short as the evidence allows. Cut anything the reader won't act on.

## Visual system (assets/report.css, added when publishing)

- Colours come from `:root` tokens: `--bg --surface --text --muted --border
  --accent --good --warn --bad`, with `-soft` variants for fills. Never
  hard-code a hex value in a component; add a token instead.
- Status colour always paired with a word or icon (colour-blind safe):
  `<span class="pill bad">Fail</span>`, not just a red dot.
- Type: system UI stack for prose, monospace for identifiers, numbers in
  tables use `font-variant-numeric: tabular-nums`. Body 16px, line length
  ≤ 72ch.
- Spacing: one rhythm (`--space` multiples). Sections separated by space, not
  rules. Print is denser (10 pt body) and always two-column where `.cols` is used.
- One colour meaning per page (e.g. blue = measured or learned, orange = set by
  hand, grey = plumbing), stated in the figure key and caption.

## Components (assets/report.css; shown in assets/template-classic.html and template-brief.html)

| Class | Use |
|---|---|
| `.byline` / `.lede` | Who, when, scope / the opening paragraph |
| `figure.diagram`, `.fig-head`, `.key`, `.dot` | Titled full-width figure with a colour key |
| `.flow` `.group` `.node` `.arrow` `.stage` `.bars` `.meter` | HTML diagrams (see `references/diagrams.md`) |
| `.cols` / `.split` | Two flowing columns / two explicit columns |
| `ol.runin`, `ul.runin` | Lists with bold run-in leads |
| `.panel` | Neutral boxed section (closing "next" box) |
| `.summary`, `.stats` / `.stat` | Boxed summary and key-number tiles (dashboards) |
| `.callout.info|.good|.warn|.bad` | One important note; max one or two per page |
| `.table-wrap > table` | Any table; wrapper scrolls horizontally on phone |
| `.pill.good|.warn|.bad` | Inline status |
| `details > summary`, `pre > code` | Logs, raw data, method; keep excerpts short |

## Charts

- Pick the form by the question: change over time → line; compare categories
  → horizontal bar sorted by value; part of whole → stacked bar (not pie);
  distribution → histogram/box.
- Inline SVG with `viewBox` and `width:100%` so it scales; use
  `fill="var(--accent)"` etc. so it follows the theme.
- Axis labels with units, direct labels over legends, no 3-D, no gradients.
- If interactive charting is needed: `https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js`
  and read colours from CSS variables via `getComputedStyle`.

## Writing

- Headings are claims. Sentences are short. Numbers have units.
- Name things exactly (file paths, commit SHAs, board IDs) in `<code>`.
- Say what is measured vs. inferred. Say what was *not* tested.
- Absolute dates only. People referred to by role or as they asked;
  they/them when pronouns are unknown.

## Accessibility

- `<html lang="en">`, one `<h1>`, ordered heading levels.
- Every SVG chart has `role="img"` and an `aria-label` summarising it.
- Contrast ≥ 4.5:1 for text in both themes (the template tokens satisfy this).
- Interactive bits work with keyboard; no information only on hover.

## Publishing

Reports are saved under `reports_dir` and served from `base_url` by a local
web server; both are user-configurable. See *Configuration* in `SKILL.md`.
Because the page is one file, it can also be emailed or attached as-is.

## PDF output

A PDF is the same page printed by headless Chromium: light theme, US Letter by
default, every `<details>` forced open. Design for that too:

- Collapsed sections are fully expanded on paper, so keep them trimmed —
  a 2,000-line log in a `<details>` becomes 40 pages.
- Content shown only on hover, click or in a non-default tab is lost; put the
  numbers in visible text or a table as well.
- Wide tables are cut at the page edge; keep columns few or use
  `pdf_page_size: "Letter landscape"`.
- `break-inside: avoid` on cards, figures, nodes and stat tiles keeps them
  whole; a figure taller than about half a page may jump to the next page and
  leave a gap, so keep diagrams compact.
- `.cols` is two columns on paper; a long block balances across a page break,
  which is fine on paper but is another reason to keep blocks short.
