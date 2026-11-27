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
light/dark, phone layout) and the light/dark toggle, so **never write CSS or the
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
2. **Plan in one breath:** the reader and the one insight → the summary. Shape:
   Summary → key numbers → findings (headings are claims) → next steps →
   appendix (`<details>`). Title: 2–4 words, never "Report: …".
3. **Author** = `python3 $S/scripts/publish_report.py --config` → `author`,
   verbatim (nothing appended). If empty, ask the user and save it to
   `$S/config.json`.
4. **Write the fragment** with one Write, to a draft path outside the reports
   directory (e.g. the scratchpad or `./reports/<slug>/index.html`). Don't read
   the template unless you need an example: the classes below are all there is.

   ```html
   <title>Two To Four Words</title>
   <meta name="description" content="One sentence: what the report concludes.">
   <main>
     <header><h1>…</h1><p class="subtitle">scope</p>
       <ul class="meta"><li><b>Date</b> 2026-10-18</li><li><b>Author</b> …</li><li><b>Scope</b> <code>…</code></li></ul></header>
     <section class="summary"><h2>Summary</h2><p>… <strong>the ask</strong></p></section>
     <div class="stats"><div class="stat"><div class="label">…</div><div class="value">…</div><div class="delta">…</div></div></div>
     <section><h2>Claim</h2> … </section>
     <footer>Generated 2026-10-18 · Source: …</footer>
   </main>
   ```

   | Class / element | Use |
   |---|---|
   | `.summary` | opening answer box |
   | `.stats > .stat > .label .value .delta` | key-number tiles; `.delta.up-bad/.down-bad/.up-good/.down-good` colour the change |
   | `.callout.info/.good/.warn/.bad` | one or two important notes |
   | `.table-wrap > table`, `td.num` / `th.num` | every table (scrolls on phones); numbers right-aligned |
   | `.pill.good/.warn/.bad` | status, always with a word |
   | `figure > svg + figcaption` | inline SVG chart: `viewBox`, `role="img"`, `aria-label`, colours `var(--accent)` `var(--good)` `var(--bad)` `var(--muted)` |
   | `details > summary`, `pre > code` | method, logs (trim them: the PDF prints them open) |

   Tokens for any extra `<style>`: `--bg --surface --text --muted --border
   --accent --good --warn --bad` (+ `-soft`), `--code-bg --space --radius`.
   Rules: one file; scripts only from cdnjs/jsdelivr/unpkg with an exact
   version; ≤ 16 MB; no secrets, internal hostnames or customer data unless the
   user cleared that audience. Charts beyond a few bars, accessibility and PDF
   layout details: `references/design.md`.
5. **Publish** (it runs the checker first and refuses on errors, so no separate
   check is needed):

   ```bash
   python3 $S/scripts/publish_report.py <draft.html> --slug <slug> [--pdf] [--description "..."]
   ```

   `--pdf` when the user wants a PDF or it will be emailed/printed/archived.
   Same slug = update in place; before reusing a slug you didn't create this
   session, check `--list`. Fix any ERROR it prints and run it again.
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
