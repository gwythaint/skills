# The magazine style

A feature story: a project's arc, a milestone, a write-up meant to be read end
to end and printed. It opens on a moment, not a conclusion, and earns the
reader's attention with pictures and big numbers before it explains.
`assets/template-magazine.html` shows every piece in use.

```html
<meta name="report-style" content="magazine">
<meta name="running-head" content="Closing the Ring · Jay, a neural player · December 2026">
```

`running-head` is the foot of every PDF page but the first, with the page
number (defaults to the `<title>`). It needs Chromium 131 or newer; the PDF
step picks one if installed and says so when none is.

## Shape

```
header.cover        dark band: .kicker · h1 (one <em> word in the accent) · .standfirst · hero figure + figcaption
.cols > p.dropcap   the opening scene, ~200 words, two serif justified columns
.bignums            4–5 numbers the reader should remember, each with a short label
p.byline            who wrote it, for whom, when; where the numbers come from; what is inferred
nav.inside          contents: <a href="#p2"><i>2</i>Part title</a> …
section.part#p2     one per part; each starts a new PDF page
  p.kicker          "Part one · 14 July to 24 November"
  h2                a headline that is a claim
  p.standfirst      italic one- or two-sentence summary of the part
  … .cols, figures, .cards, .split with aside.sidebar, blockquote.pull, tables …
footer              sources, colophon
```

Parts a story usually has: the arc (how it started), the turn (what changed),
the machine (how it works, with the big diagram), the cast or the comparison,
the ledger (not solved, what next), and a coda (where to look, a glossary).

## Components (in addition to every brief/classic class)

| Class | Use |
|---|---|
| `header.cover` | Dark band at the top; inside it every token flips to light-on-dark, so figures and SVGs drawn with `var(--text)` just work |
| `.kicker` (`.plain`) | Small spaced capitals above a headline or a block; orange, or ink with `.plain` |
| `h1 em` | The accent word of the title |
| `.standfirst` | The italic summary under a headline (and the large one on the cover) |
| `.frames > figure.frame > .shot (.fhead + svg) + figcaption` | A strip of small framed pictures: a sequence, before/after, variants |
| `p.dropcap` | First paragraph of the story |
| `.cols` / `.cols.three` | Serif, justified, hyphenated story text in two or three columns |
| `.bignums > div > b + span` | Big condensed numbers with labels, between rules |
| `nav.inside > b + a > i` | The contents line |
| `section.part` | A part: heavy rule, kicker, headline, standfirst; new page in print |
| `.cards > .card > p.kicker (b.n + date) + h3 + p + p.result` | Numbered steps or breakthroughs, the result under a rule |
| `aside.sidebar > p.kicker + …` | Boxed sidebar (a finding list, "who taught what", a verdict) beside `.cols` or text in a `.split` |
| `blockquote.pull > p` | A sentence worth reading twice, under an accent rule |
| tables | Ruled, no box; spaced-caps header over a heavy rule |

## Writing it

- Open on one concrete, dated scene with its numbers; step back in the second
  paragraph. The cover picture shows the same scene.
- Every part's headline is a claim; its standfirst says what the part shows.
- One colour meaning across every page (e.g. orange = set by hand, blue =
  learned), stated in the first figure that uses it.
- Mark your own readings as yours ("as I read it"); say what is measured and
  what is not, in the byline and in a ledger part.
- Keep a `.cols` block to about a page; between blocks put a figure, cards, a
  sidebar or a pull quote. At most one pull quote per part.
- A part is a printed page or two: a reader can be sent to it.
