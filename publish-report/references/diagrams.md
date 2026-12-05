# Diagrams and the two-column page

The page shape is a document that prints well: a byline and a one-paragraph
lede, then **full-width figures** alternating with **two-column text**, ending
in a boxed panel. `assets/template-brief.html` shows every piece in use
(`<meta name="report-style" content="brief">`). The diagram classes work in
every style.

```
h1 · .byline · .lede            full width
figure.diagram                  full width: the one picture of the system
.cols                           two flowing columns: findings, lists, notes
figure.diagram                  full width: timeline, chart, second picture
.cols  or  .split               more text, or code beside its explanation
.panel                          where to go next, with a small table
details · footer
```

## Choosing the picture

Draw a diagram whenever the work has structure the reader would otherwise
rebuild in their head. One good full-width figure beats three small ones.

| The work has… | Draw | With |
|---|---|---|
| a pipeline, data flow, call chain, architecture | box-and-arrow flow | `.flow` / `.group` / `.node` (HTML) |
| stages the reader walks top to bottom | numbered bands | `.stage` + `.node` |
| events over weeks or months, parallel workstreams | timeline with marks and bars | inline SVG |
| shares, levels, a few compared values | small bars inside a box or row | `.bars` + `.meter` |
| a loop, a feedback path, geometry, lanes | free drawing | inline SVG |
| code that is the clearest statement of the design | code beside notes | `.split > pre + ul.runin` |

Prefer HTML boxes for anything with sentences in it: they wrap, reflow on a
phone (flows turn vertical below 720px) and follow the theme. Use SVG when
position carries meaning (time, angle, distance) or arrows must go anywhere.

## Figure frame

```html
<figure class="diagram">
  <div class="fig-head"><b>Title saying what the picture shows</b>
    <ul class="key"><li><i class="dot accent"></i>measured</li><li><i class="dot warn"></i>set by hand</li><li><i class="dot"></i>plumbing</li></ul></div>
  <p class="fig-sub">optional: which build, which window, what is a sketch</p>
  … diagram …
  <figcaption>What to notice, and what the colours mean.</figcaption>
</figure>
```

Give the colours **one meaning across the whole page** and say it in the key
and the caption (here: blue = learned or measured, orange = set by hand, grey =
plumbing). `.dot.accent/.good/.warn/.bad` and plain `.dot` (muted) match the
tokens.

## Box-and-arrow flow (HTML)

```html
<div class="flow">                                   <!-- a row; vertical on phones -->
  <div class="node narrow"><b>Input</b><p>packets as sent</p></div>
  <span class="arrow" aria-hidden="true"></span>
  <div class="node wide"><b>One table</b><p>256 rows of 32 numbers</p></div>
</div>
<span class="arrow down" aria-hidden="true"></span>   <!-- centred down-arrow between rows -->
<div class="group">                                  <!-- side by side, equal widths (fan-out) -->
  <div class="node warn"><b>Instincts</b><span class="tag"><i class="dot warn"></i>set by hand</span><p>…</p></div>
  <div class="node accent"><b>Voters</b><span class="tag"><i class="dot accent"></i>fitted</span><p>…</p></div>
</div>
<span class="arrow down" aria-hidden="true" data-label="one course"></span>
<div class="node"><b>Command</b><p>heading and boost</p></div>
```

- `.node` first `<b>` is its title; `.tag` a muted line with a dot; `<p>` the
  text (one or two short sentences). `.accent/.warn/.good/.bad` give it a
  coloured edge; `.ghost` is dashed (removed, planned, external).
- `.narrow` / `.wide` change a node's share of a row.
- `.arrow` between flow items; `data-label="…"` puts a few words on it.
  `.flow.down` is a vertical column; `.flow.keep` stays a row on phones.
- Flows nest: a `.group` or another `.flow` can sit inside a `.flow`.
- Feedback loops and arrows that skip rows don't fit HTML; use SVG.

## Numbered stages

```html
<div class="stage"><span class="n">1</span><b>Sense</b> what is round him</div>
<div class="group"> …nodes… </div>
<div class="stage"><span class="n">2</span><b>Decide</b> what to do, and where to aim</div>
```

Inline numbered marks tie a diagram to numbered text:
`<span class="mark">5</span>` in a node, and the same number on the heading or
list item it points to.

## Bars inside a box

```html
<div class="bars">
  <span>enclose</span><div class="meter accent"><span style="--v:78%"></span></div><b>+2.7</b>
  <span>strike</span><div class="meter"><span style="--v:50%"></span></div><span>+0.05</span>
</div>
```

`--v` is the bar length (0–100%). Three columns: label, bar, value. A bar
whose length is a sketch, not data, says so in the caption.

## Timeline and free drawings (SVG)

```html
<div class="scroll">   <!-- scrolls sideways on phones instead of shrinking the text -->
<svg viewBox="0 0 900 120" role="img" aria-label="Timeline: … what it shows …">
  <defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M0 0L10 5L0 10z" fill="var(--muted)"/></marker></defs>
  <g font-family="system-ui, sans-serif" font-size="12" fill="var(--muted)">
    <line x1="20" y1="30" x2="880" y2="30" stroke="var(--text)" stroke-width="1.5"/>
    <circle cx="230" cy="30" r="9" fill="var(--text)"/>
    <text x="230" y="34" font-size="10" font-weight="700" fill="var(--bg)" text-anchor="middle">2</text>
    <rect x="190" y="70" width="690" height="12" rx="3" fill="var(--warn)"/>
    <text x="182" y="80" text-anchor="end">Stage A</text>
    <path d="M860 100 C 900 100, 900 20, 860 20" fill="none" stroke="var(--accent)" stroke-dasharray="4 3" marker-end="url(#tip)"/>
  </g>
</svg></div>
```

- `viewBox` 900 wide matches the page; font-size ≥ 11 in viewBox units.
- Colours only through `var(--…)` so dark mode and print work.
- Numbered marks match a numbered list in the text (`<li><b>★ 26 August.</b>`):
  ringed marks = breakthroughs. Direct labels beside bars, no legend lookup.
- Unique marker ids per SVG (`tip1`, `tip2`) when there are several.
- `role="img"` and an `aria-label` that states what the picture shows.

## Two columns

- `.cols`: text flows down the left column then the right. Keep one block to
  about a page of text (≈ 600 words); then a figure, then the next block. On
  screen, longer blocks make the reader scroll back up.
- `.split` (`.wide-left` / `.wide-right` for 3:2): two explicit columns, e.g.
  a code excerpt beside its explanation, or two figures side by side.
- Both are one column below 720px and always two in print.
- Inside them, lists with a bold run-in lead read best:
  `<ol class="runin"><li><b>14 July.</b> One step of the story.</li></ol>`.
  Use `<b>★ …</b>` to flag the items the figure rings.
- Headings stay with their text; list items, nodes and callouts don't split
  across columns.
