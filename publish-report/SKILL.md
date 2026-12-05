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

Write **one HTML fragment** (content only), publish it into the user's reports
directory, and hand back its URL on the local web server. Publishing adds the
document skeleton, the standard stylesheet (`assets/report.css`: theme tokens,
light/dark, phone layout) and the light/dark selector, so **never write CSS or the
theme script yourself**: that boilerplate costs more than the report.

`S=<this skill's directory>` below.

## When to publish

- **Publish** when the work is for other readers (a team, a reviewer, "to send
  to X", a channel), the user asks for a report/page/PDF, or a long, tabular or
  visual result reads better as a page.
- **Answer in chat and offer the page in one line** when the user only wants
  your verdict and names no other reader.
- **Don't publish** quick fixes, code advice, or docs that belong in the repo.

## Workflow

1. **Only verified content.** Numbers, logs and conclusions you observed in this
   session. Mark inferences as inferred; never invent data for a chart.
2. **Pick the style**, then plan in one breath: the reader, the one insight,
   and **the picture** (what structure would the reader otherwise rebuild in
   their head: a flow, a timeline, stages, shares). Title: 2–4 words, never
   "Report: …". The user's choice wins; else config `style` (default `brief`).

   | `report-style` | For | Shape | Template · guide |
   |---|---|---|---|
   | `classic` | status pages, dashboards, short results | header + meta row → `.summary` box → `.stats` tiles → single-column sections (headings are claims) → `<details>` | `assets/template-classic.html` · `references/design.md` |
   | `brief` | investigations, designs, explanations for engineers | title + `.byline` → `.lede` → full-width figure → `.cols` of findings → figure → `.cols` → `.panel` → `<details>` | `assets/template-brief.html` · `references/diagrams.md` |
   | `magazine` | a story told to a wider audience: a project's arc, a milestone, a write-up meant to be read end to end and printed | dark `header.cover` (kicker, h1 with `<em>`, standfirst, hero figure) → `.cols` with `.dropcap` → `.bignums` → byline → `nav.inside` → one `section.part` per part (each a new PDF page, with running foot and page numbers) | `assets/template-magazine.html` · `references/magazine.md` |

3. **Author** = `python3 $S/scripts/publish_report.py --config` → `author`,
   verbatim (nothing appended). If empty, ask the user and save it to
   `$S/config.json`.
4. **Write the fragment** with one Write, to a draft path outside the reports
   directory (e.g. the scratchpad or `./reports/<slug>/index.html`). Start from
   the style's template (read it: it shows every class in use) and read the
   style's guide; read `references/diagrams.md` before drawing any diagram.
   Every fragment starts:

   ```html
   <title>Two To Four Words</title>
   <meta name="description" content="One sentence: what the report concludes.">
   <meta name="report-style" content="brief">   <!-- classic | brief | magazine -->
   <main> … <footer>Generated 2026-10-18 · Source: …</footer></main>
   ```

   Classes shared by all three styles (magazine adds its own, listed in
   `references/magazine.md`):

   | Class / element | Use |
   |---|---|
   | `.byline`, `.lede` | italic who/when/scope line; opening paragraph with a bold run-in |
   | `figure.diagram > .fig-head (b + ul.key) … figcaption` | full-width titled figure with a colour key (`.dot.accent/.warn/.good/.bad`, plain = muted) |
   | `.flow` `.group` `.node` `.arrow` (`.down`, `data-label`) | box-and-arrow diagram in HTML: rows, fan-outs, labelled arrows; vertical on phones |
   | `.stage > .n + b` · `.mark` · `.bars` / `.meter` (`--v`) | numbered bands · inline numbered mark · small level bars inside a box |
   | `.scroll > svg` | timeline or free drawing: `viewBox`, `role="img"`, `aria-label`, colours only `var(--…)` |
   | `.cols` · `.split` (`.wide-left/-right`) | two flowing columns (≤ ~600 words per block) · two explicit columns (code beside notes) |
   | `ol.runin` / `ul.runin` | lists whose items start with a bold lead (`<b>★ 26 August.</b>`) |
   | `.panel` · `.callout.info/.good/.warn/.bad` | boxed closing panel · one or two important notes |
   | `.table-wrap > table`, `td.num` · `.pill.good/.warn/.bad` | every table; numbers right-aligned · status, always with a word |
   | `.stats > .stat` · `.summary` | key-number tiles · boxed summary, for dashboards and status pages |
   | `details > summary`, `pre > code` | method, logs (trim them: the PDF prints them open) |

   Tokens for any extra `<style>`: `--bg --surface --text --muted --border
   --accent --good --warn --bad` (+ `-soft`), `--code-bg --space --radius`.
   Rules: one file; scripts only from cdnjs/jsdelivr/unpkg with an exact
   version; ≤ 16 MB; no secrets, internal hostnames or customer data unless the
   user cleared that audience. Charts, accessibility and PDF layout:
   `references/design.md`.
5. **Publish** (it runs the checker first and refuses on errors, so no separate
   check is needed):

   ```bash
   python3 $S/scripts/publish_report.py <draft.html> --slug <slug> [--pdf] [--description "..."]
   ```

   `--pdf` when the user wants a PDF or it will be emailed/printed/archived.
   Same slug = update in place; before reusing a slug you didn't create this
   session, check `--list`. Fix any ERROR it prints and run it again.
   Every page gets light/dark and the theme selector: a three-way control
   **Auto · Light · Dark** at the **top right of the report's header**, inside
   the content column on the same line as the first line (Auto, the default,
   follows the system preference; hidden in print and PDF). Keep that spot
   free: don't put your own button or badge there, and don't write a toggle. Publishing adds
   the selector to a page with its own theme, and gives every other HTML file in the
   report's folder (generated coverage listings, llvm-cov HTML) a switchable
   dark theme. Files copied in later: `publish_report.py --theme-all`.
6. **Hand back** one line: what the report concludes, and the URL (and PDF
   link). Don't paste the report into chat. If it will be posted somewhere, add
   a 2–3 line ready-to-paste blurb with the link.

To update a report, edit the same draft and publish with the same slug; if the
draft is gone, `publish_report.py --fetch <slug>` copies the published page out.

Setup (where reports go, the URL, the server, `systemd`), PDF and gallery
details, and what to do when the URL doesn't load: `references/setup.md`.

## Never publish

- Pages imitating a real organisation's or person's branding, or presented as
  an official record that they aren't.
- Fabricated logs, results, receipts or reviews presented as genuine.
- Forms that collect credentials or payment details.
- Files you did not write without reading them in full first.
