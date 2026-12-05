"""Add the HTML document skeleton a page leaves out, the way a hosted publish would.

Pages may be authored as fragments (styles, markup, scripts, maybe a <title>)
with no <!doctype>, <html>, <head> or <body>. ensure_skeleton() returns a full
document and the list of pieces it added; a complete page comes back unchanged.
"""
import html as htmllib
import os
import re

from theme import ensure_theme

DOCTYPE_RE = re.compile(r"^\s*<!doctype\s+html[^>]*>", re.I)
HTML_OPEN_RE = re.compile(r"<html\b[^>]*>", re.I)
HEAD_OPEN_RE = re.compile(r"<head\b[^>]*>", re.I)
BODY_OPEN_RE = re.compile(r"<body\b[^>]*>", re.I)
CHARSET_RE = re.compile(r"<meta\b[^>]*\bcharset\s*=", re.I)
VIEWPORT_RE = re.compile(r"<meta\b[^>]*\bname\s*=\s*[\"']?viewport", re.I)
TITLE_RE = re.compile(r"<title\b[^>]*>.*?</title\s*>", re.I | re.S)
H1_RE = re.compile(r"<h1\b[^>]*>(.*?)</h1\s*>", re.I | re.S)
# Head-only elements that belong in <head> when a fragment carries them.
HEAD_ELEMS_RE = re.compile(
    r"<title\b[^>]*>.*?</title\s*>|<meta\b[^>]*>|<link\b[^>]*>|<base\b[^>]*>", re.I | re.S)

# Regions whose <title>/<meta>/<link> are not the page's (SVG titles, code samples).
OPAQUE_RE = re.compile(r"<(svg|script|style|pre|template|textarea)\b.*?</\1\s*>", re.I | re.S)

CHARSET = '<meta charset="utf-8">'
VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'


def _outside_opaque(rx, text):
    """Matches of rx that are not inside an OPAQUE_RE region."""
    spans = [m.span() for m in OPAQUE_RE.finditer(text)]
    return [m for m in rx.finditer(text) if not any(a <= m.start() < b for a, b in spans)]


def _fallback_title(page, fallback):
    m = H1_RE.search(page)
    if m:
        text = htmllib.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        if text:
            return text
    return fallback


ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
STYLE_OPEN_RE = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.I | re.S)
STYLE_META_RE = re.compile(r"<meta\b[^>]*\bname\s*=\s*[\"']?report-style[\"']?[^>]*\bcontent\s*=\s*[\"']?([\w-]+)", re.I)
STYLES = ("classic", "brief", "magazine")
DEFAULT_STYLE = "brief"


def page_style(page, default=None):
    """The page's report style: its <meta name="report-style">, else the configured
    default. "none" means the page brings its own stylesheet."""
    m = STYLE_META_RE.search(page)
    if m:
        return m.group(1).lower()
    if default is None:
        try:
            from report_config import load_config
            default = load_config().get("style") or DEFAULT_STYLE
        except SystemExit:
            default = DEFAULT_STYLE
    return default


def _asset(name):
    with open(os.path.join(ASSETS, name), encoding="utf-8") as f:
        return f.read()


def ensure_skeleton(page: str, fallback_title: str = "Report", style=None):
    """The page as published: the document skeleton it leaves out and, for a page
    that brings no theme of its own (no --bg token in its styles), the standard
    report stylesheet (assets/report.css, before the page's own styles, so they
    still override it) and the light/dark toggle (assets/report-theme.js).
    <meta name="report-style" content="classic|brief|magazine"> picks the style
    layer added on top (default: config "style"); content="none" turns it off."""
    out, added = _ensure_skeleton(page, fallback_title)
    own_css = "".join(m.group(1) for m in STYLE_OPEN_RE.finditer(out))
    style = page_style(out, style)
    if "--bg:" not in own_css and style != "none":
        if style not in STYLES:
            style = DEFAULT_STYLE
        m = re.search(r"</title\s*>|<head\b[^>]*>", out, re.I)
        css = _asset("report.css") + _asset(f"style-{style}.css")
        out = out[:m.end()] + f'\n<style data-report-style="{style}">\n' + css + "</style>" + out[m.end():]
        added.append(f"standard stylesheet ({style})")
        if "report-theme" not in out:
            i = out.lower().rfind("</body")
            out = out[:i] + "<script>\n" + _asset("report-theme.js") + "</script>\n" + out[i:]
            added.append("theme toggle")
    # A page that brings its own theme still gets a switch (and an unswitchable
    # dark block is made switchable); its dark theme itself is the checker's job.
    out, changes = ensure_theme(out, shim=False)
    added.extend(changes)
    return out, added


def _ensure_skeleton(page: str, fallback_title: str = "Report"):
    added = []
    if HTML_OPEN_RE.search(page):
        # A document with <html>: fill in only what is missing.
        out = page
        if not DOCTYPE_RE.match(out):
            out = "<!doctype html>\n" + out.lstrip()
            added.append("<!doctype html>")
        if not HEAD_OPEN_RE.search(out):
            m = HTML_OPEN_RE.search(out)
            out = out[:m.end()] + "\n<head>\n</head>" + out[m.end():]
            added.append("<head>")
        if not re.search(r"<html\b[^>]*\blang\s*=", out, re.I):
            out = HTML_OPEN_RE.sub(lambda m: m.group(0)[:-1].rstrip() + ' lang="en">', out, count=1)
            added.append('lang="en"')
        inject = []
        if not CHARSET_RE.search(out):
            inject.append(CHARSET)
            added.append("charset")
        if not VIEWPORT_RE.search(out):
            inject.append(VIEWPORT)
            added.append("viewport")
        if not _outside_opaque(TITLE_RE, out):
            inject.append(f"<title>{htmllib.escape(_fallback_title(out, fallback_title))}</title>")
            added.append("<title>")
        if inject:
            m = HEAD_OPEN_RE.search(out)
            out = out[:m.end()] + "\n" + "\n".join(inject) + out[m.end():]
        return out, added

    # A fragment: hoist head-only elements, wrap the rest in <body>.
    body = DOCTYPE_RE.sub("", page, count=1)
    hoist = _outside_opaque(HEAD_ELEMS_RE, body)
    head_elems = [m.group(0) for m in hoist]
    for m in reversed(hoist):
        body = body[:m.start()] + body[m.end():]
    body = re.sub(r"</?(head|body)\b[^>]*>", "", body, flags=re.I).strip()
    head = []
    if not any(CHARSET_RE.search(e) for e in head_elems):
        head.append(CHARSET)
        added.append("charset")
    if not any(VIEWPORT_RE.search(e) for e in head_elems):
        head.append(VIEWPORT)
        added.append("viewport")
    if not any(TITLE_RE.match(e) for e in head_elems):
        head.append(f"<title>{htmllib.escape(_fallback_title(body, fallback_title))}</title>")
        added.append("<title>")
    head.extend(head_elems)
    added[:0] = ["<!doctype html>", "<html lang=\"en\">", "<head>", "<body>"]
    out = ("<!doctype html>\n<html lang=\"en\">\n<head>\n" + "\n".join(head) +
           "\n</head>\n<body>\n" + body + "\n</body>\n</html>\n")
    return out, added
