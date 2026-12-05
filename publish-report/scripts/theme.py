"""Give every page of the reports site a light and a dark theme, and a switch.

ensure_theme(html) returns the page and what it changed:
  * a `@media (prefers-color-scheme: dark)` block that a switch cannot override
    (no data-theme guard) is rewritten into the guarded form the report pages
    use: `:root:not([data-theme="light"]) …` inside the media query, plus the
    same rules under `:root[data-theme="dark"]`;
  * a page with no dark theme at all gets one (shim=True): matching colours
    for known generated pages (gcov line listings), the browser's own dark
    rendering for unstyled pages, an inverted rendering for anything else;
  * a page with no theme switch gets assets/report-theme.js and an Auto/Light/Dark
    selector (top right of its <main>, or fixed to the corner if it has none), so the choice is the same one every report remembers.
guard_css(css) does the first step for a stylesheet file. theme_dir() applies
both to every page and stylesheet under a directory. Every step is idempotent.
"""
import os
import re
import tempfile
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
GUARD = ':root:not([data-theme="light"])'
FORCE = ':root[data-theme="dark"]'

DARK_RE = re.compile(r"prefers-color-scheme\s*:\s*dark", re.I)
MEDIA_RE = re.compile(r"@media\s*\(\s*prefers-color-scheme\s*:\s*dark\s*\)\s*\{", re.I)
SWITCH_RE = re.compile(r"theme-toggle|data-theme-choice|report-theme", re.I)
STYLE_RE = re.compile(r"(<style\b[^>]*>)(.*?)(</style\s*>)", re.I | re.S)
LINK_CSS_RE = re.compile(r"<link\b[^>]*\brel\s*=\s*[\"']?stylesheet[^>]*>", re.I)
HREF_RE = re.compile(r"\bhref\s*=\s*[\"']([^\"']+)[\"']", re.I)

BUTTON_CSS = (".theme-toggle{float:right;position:relative;z-index:1;display:inline-flex;margin:0 0 8px 16px;"
              "border:1px solid GrayText;border-radius:6px;overflow:hidden;font:500 12px/1 system-ui,sans-serif}"
              ".theme-toggle.floating{float:none;position:fixed;top:12px;right:12px;z-index:2147483000;margin:0}"
              ".theme-toggle button{font:inherit;background:Canvas;color:CanvasText;border:0;padding:5px 10px;cursor:pointer}"
              ".theme-toggle button+button{border-left:1px solid GrayText}"
              ".theme-toggle button[aria-checked=true]{background:Highlight;color:HighlightText}"
              "@media print{.theme-toggle{display:none}}")

# Dark themes for pages that have none, written as plain dark media blocks;
# guard_css() turns each into the switchable form.
SHIM_GCOV = """:root { color-scheme: light; }
@media (prefers-color-scheme: dark) {
  :root { color-scheme: dark; }
  body { background: #1b1b1a; color: #e4e3dd; }
  .covered { background-color: #1d3b26; }
  .missed { background-color: #4a2020; }
  .neutral { color: #8d8c85; }
  .lineno { color: #77766f; }
}"""
SHIM_PLAIN = """:root { color-scheme: light; }
@media (prefers-color-scheme: dark) {
  :root { color-scheme: dark; }
  a { color: #8aa8ff; }
  a:visited { color: #c3a6ff; }
}"""
SHIM_INVERT = """@media (prefers-color-scheme: dark) {
  :root { filter: invert(1) hue-rotate(180deg); background: #fff; }
  img, video, picture, canvas, iframe { filter: invert(1) hue-rotate(180deg); }
}"""


def _split_selectors(sel):
    """Split a selector list on top-level commas (not those inside :has(...) etc.)."""
    parts, depth, cur = [], 0, ""
    for c in sel:
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += c
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _scoped(sel, scope):
    out = []
    for p in _split_selectors(sel):
        out.append(scope if p in (":root", "html") else
                   scope + p[len(":root"):] if p.startswith(":root") else f"{scope} {p}")
    return ", ".join(out)


def _match_brace(css, i):
    """Index of the '}' closing the block whose body starts at i."""
    depth = 1
    while i < len(css):
        if css[i] == "{":
            depth += 1
        elif css[i] == "}":
            depth -= 1
            if not depth:
                return i
        i += 1
    return -1


def guard_css(css):
    """Rewrite unguarded dark media blocks so a data-theme attribute can override them."""
    out, pos, changed = [], 0, False
    while True:
        m = MEDIA_RE.search(css, pos)
        if not m:
            break
        end = _match_brace(css, m.end())
        if end < 0:
            break
        inner = css[m.end():end]
        out.append(css[pos:m.start()])
        if "data-theme" in inner or "@" in inner:
            out.append(css[m.start():end + 1])  # already guarded, or nested at-rules: leave it
        else:
            rules = re.findall(r"([^{}]+)\{([^{}]*)\}", inner)
            guarded = "\n".join(f"  {_scoped(s.strip(), GUARD)} {{{d}}}" for s, d in rules)
            forced = "\n".join(f"{_scoped(s.strip(), FORCE)} {{{d}}}" for s, d in rules)
            out.append(f"@media (prefers-color-scheme: dark) {{\n  {GUARD} {{ color-scheme: dark; }}\n"
                       f"{guarded}\n}}\n{FORCE} {{ color-scheme: dark; }}\n{forced}")
            changed = True
        pos = end + 1
    out.append(css[pos:])
    return "".join(out), changed


def _insert_head(page, snippet):
    m = re.search(r"</head\s*>", page, re.I)
    if m:
        return page[:m.start()] + snippet + "\n" + page[m.start():]
    m = re.search(r"<html\b[^>]*>|<!doctype[^>]*>", page, re.I)
    i = m.end() if m else 0
    return page[:i] + "\n" + snippet + page[i:]


def _shim_for(page):
    styles = "".join(m.group(2) for m in STYLE_RE.finditer(page))
    if re.search(r"\.missed\s*\{", styles) and ".lineno" in styles:
        return "gcov listing", SHIM_GCOV
    if not styles.strip() and not LINK_CSS_RE.search(page) and not re.search(r"\sstyle\s*=\s*[\"'][^\"']*(color|background)", page, re.I):
        return "unstyled", SHIM_PLAIN
    return "inverted", SHIM_INVERT


def ensure_theme(page, linked_dark=False, shim=True):
    """The page with a switchable dark theme and a switch; and what was changed.
    linked_dark: a stylesheet the page links already has a dark theme.
    shim: add a dark theme to a page that has none (False for authored reports,
    which the checker requires to bring their own)."""
    changes = []

    def fix(m):
        css, changed = guard_css(m.group(2))
        if changed:
            changes.append("made its dark theme switchable")
        return m.group(1) + css + m.group(3)
    page = STYLE_RE.sub(fix, page)

    if shim and not linked_dark and not DARK_RE.search(page):
        kind, css = _shim_for(page)
        css, _ = guard_css(css)
        page = _insert_head(page, f'<style id="report-dark-shim">\n{css}\n</style>')
        changes.append(f"added a dark theme ({kind})")

    if (DARK_RE.search(page) or linked_dark) and not SWITCH_RE.search(page):
        js = (ASSETS / "report-theme.js").read_text(encoding="utf-8")
        page = _insert_head(page, f"<style>{BUTTON_CSS}</style>\n<script>\n{js}</script>")
        changes.append("added the theme switch")
    return page, changes


def _write(path: Path, text: str):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def theme_dir(d: Path, skip=(), shim=True):
    """Apply guard_css to every .css file and ensure_theme to every .html file
    under d (except paths in skip). Returns {relative path: [changes]}."""
    d = Path(d)
    report, dark_css = {}, set()
    for css_path in sorted(d.rglob("*.css")):
        text = css_path.read_text(encoding="utf-8", errors="replace")
        new, changed = guard_css(text)
        if changed:
            _write(css_path, new)
            report[str(css_path.relative_to(d))] = ["made its dark theme switchable"]
        if DARK_RE.search(new):
            dark_css.add(css_path.resolve())
    skip = {Path(s).resolve() for s in skip}
    for page_path in sorted(d.rglob("*.html")):
        if page_path.resolve() in skip or page_path.name.startswith(".tmp-"):
            continue
        text = page_path.read_text(encoding="utf-8", errors="replace")
        linked = False
        for link in LINK_CSS_RE.findall(text):
            h = HREF_RE.search(link)
            if h and "://" not in h.group(1):
                linked |= (page_path.parent / h.group(1).split("?")[0]).resolve() in dark_css
        new, changes = ensure_theme(text, linked_dark=linked, shim=shim)
        if changes:
            _write(page_path, new)
            report[str(page_path.relative_to(d))] = changes
    return report
