# Report design contract

Reports are read once, quickly, often on a phone, often forwarded. Optimise
for **the reader finding the answer in ten seconds** and trusting it.

## Structure

1. **Header** — title (2–4 words), one-line subtitle stating scope, a meta row:
   date (absolute, `2026-10-18`), author, source/scope (build ID, branch,
   target board, data window).
2. **Summary** — 2–4 sentences or ≤5 bullets. The conclusion, not the
   process. If there is a recommendation or ask, it goes here, bolded.
3. **Key numbers** (optional) — 2–4 stat tiles. Only numbers the reader
   should remember; each with a unit and a comparison ("+38 ms vs. 23.09").
4. **Findings** — one `<section>` per finding, heading phrased as a claim
   ("Boot stalls in the PCIe probe", not "PCIe"). Evidence directly under it.
5. **Details / appendix** — method, raw tables, logs, in `<details>` blocks.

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
  rules.

## Components (assets/report.css; example in assets/report-template.html)

| Class | Use |
|---|---|
| `.summary` | The opening answer box |
| `.stats` / `.stat` | Key-number tiles (grid, wraps on phone) |
| `.callout.info|.good|.warn|.bad` | One important note; max one or two per page |
| `.table-wrap > table` | Any table; wrapper scrolls horizontally on phone |
| `.pill.good|.warn|.bad` | Inline status |
| `figure > svg + figcaption` | Charts/diagrams; caption says what to notice |
| `details > summary` | Logs, raw data, method |
| `pre > code` | Logs/commands; keep excerpts short, link or attach the rest |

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
- `break-inside: avoid` on cards, figures and stat tiles keeps them whole.
