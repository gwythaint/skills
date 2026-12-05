#!/usr/bin/env python3
"""Lint a self-contained HTML report against the publish-report contract.

Usage: check_report.py PAGE.html [--strict] [--raw]

The page is checked as it will be published: a missing document skeleton
(doctype, <html>, <head>, charset, viewport, <title>) is added first, the same
way publish_report.py adds it, and reported as NOTE lines. Pass --raw to check
the file exactly as written.

Exit status: 0 = no errors, 1 = errors found (or warnings with --strict).
"""
import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skeleton import ensure_skeleton, STYLE_META_RE, STYLES  # noqa: E402

MAX_BYTES = 16 * 1024 * 1024
SCRIPT_HOSTS = (
    "https://cdnjs.cloudflare.com/",
    "https://cdn.jsdelivr.net/npm/",
    "https://unpkg.com/",
    "https://cdn.tailwindcss.com",
    "https://code.jquery.com/",
)
STYLE_HOSTS = ("https://fonts.googleapis.com/", "https://fonts.gstatic.com/")
# name@1.2.3 (optionally -pre); cdnjs uses /ajax/libs/name/1.2.3/
PINNED = re.compile(r"(@\d+\.\d+\.\d+[\w.-]*(/|$))|(/ajax/libs/[^/]+/\d+\.\d+\.\d+[\w.-]*/)|(code\.jquery\.com/[\w.-]*\d+\.\d+\.\d+)")
SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"), "GitHub token"),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"), "GitLab token"),
    (re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key)\s*[:=]\s*['\"]?[^\s'\"<]{6,}"), "credential-looking assignment"),
]
PRIVATE_IP = re.compile(r"\b(10\.\d{1,3}|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "source", "track", "wbr"}
COLS_MAX_WORDS = 900   # about one printed page in two columns


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self._in_title = "", False
        self.h1 = 0
        self.meta = {}
        self.scripts, self.styles, self.other_src = [], [], []
        self.lang = None
        self.svgs = self.svgs_labelled = 0
        self._svg_depth = 0
        self._cols_depth = 0          # open-element depth inside a .cols block (0 = outside)
        self._cols_words = 0
        self.cols_blocks = []         # word count of each .cols block

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            if self._cols_depth:
                self._cols_depth += 1
            elif "cols" in (a.get("class") or "").split():
                self._cols_depth, self._cols_words = 1, 0
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title" and not self._svg_depth:
            self._in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            if a.get("name"):
                self.meta[a["name"].lower()] = a.get("content", "")
            if a.get("charset"):
                self.meta["charset"] = a["charset"]
        elif tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        elif tag == "link" and "stylesheet" in (a.get("rel") or ""):
            self.styles.append(a.get("href", ""))
        elif tag in ("img", "iframe", "video", "audio", "source", "embed") and a.get("src"):
            self.other_src.append(a["src"])
        elif tag == "svg":
            self.svgs += 1
            self._svg_depth += 1
            if a.get("aria-label") or a.get("aria-labelledby") or a.get("aria-hidden") == "true":
                self.svgs_labelled += 1

    def handle_endtag(self, tag):
        if self._cols_depth and tag not in VOID:
            self._cols_depth -= 1
            if not self._cols_depth:
                self.cols_blocks.append(self._cols_words)
        if tag == "title":
            self._in_title = False
        elif tag == "svg" and self._svg_depth:
            self._svg_depth -= 1

    def handle_data(self, data):
        if self._cols_depth:
            self._cols_words += len(data.split())
        if self._in_title:
            self.title += data


def check_text(html: str):
    errors, warns = [], []
    size = len(html.encode("utf-8"))
    if size > MAX_BYTES:
        errors.append(f"page is {size/1e6:.1f} MB; limit is 16 MB")
    s = Scan()
    s.feed(html)

    if not html.lstrip().lower().startswith("<!doctype html>"):
        errors.append("missing <!doctype html> as first line")
    if "charset" not in s.meta:
        errors.append('missing <meta charset="utf-8">')
    if "width=device-width" not in s.meta.get("viewport", ""):
        errors.append("missing viewport meta (width=device-width)")
    if not s.lang:
        warns.append('<html> has no lang attribute')

    title = s.title.strip()
    words = len(title.split())
    if not title:
        errors.append("missing <title>")
    elif title == "Report Title Here":
        errors.append("<title> is still the template placeholder")
    elif not 2 <= words <= 4:
        warns.append(f'title "{title}" has {words} words; aim for a 2-4 word name')
    if re.search(r"(?i)^report\s*:|explainer$|:\s*explainer", title):
        warns.append(f'title "{title}" reads like a label; use a plain name')
    if not s.meta.get("description") or s.meta["description"].startswith("One sentence saying"):
        warns.append("missing or placeholder <meta name=description>")
    if s.h1 != 1:
        warns.append(f"expected exactly one <h1>, found {s.h1}")

    if ":root" not in html:
        errors.append("no :root colour tokens")
    if "prefers-color-scheme: dark" not in html and "prefers-color-scheme:dark" not in html:
        errors.append("no @media (prefers-color-scheme: dark) block")
    if ':root:not([data-theme="light"])' not in html:
        errors.append('dark media query not guarded by :root:not([data-theme="light"])')
    if ':root[data-theme="dark"]' not in html:
        errors.append('no :root[data-theme="dark"] override')
    if not re.search(r"body\s*\{[^}]*background", html):
        errors.append("body has no explicit background")

    for src in s.scripts:
        if src.startswith("data:"):
            continue
        if not src.startswith(SCRIPT_HOSTS):
            errors.append(f"script from disallowed origin: {src}")
        elif "cdn.tailwindcss.com" not in src and not PINNED.search(src):
            errors.append(f"script version not pinned exactly: {src}")
    for href in s.styles:
        if href and not href.startswith(STYLE_HOSTS) and not href.startswith("data:"):
            errors.append(f"stylesheet from disallowed origin: {href}")
    for src in s.other_src:
        if not src.startswith("data:"):
            warns.append(f"external/relative media reference won't survive forwarding: {src}")

    for m in re.finditer(r"(localStorage|sessionStorage|indexedDB)", html):
        window = html[max(0, m.start() - 200):m.start()]
        if "try" not in window:
            warns.append(f"{m.group(1)} access near offset {m.start()} may not be wrapped in try/catch")
            break

    if s.svgs > s.svgs_labelled:
        warns.append(f"{s.svgs - s.svgs_labelled} <svg> element(s) lack aria-label/aria-hidden")
    m = STYLE_META_RE.search(html)
    if m and m.group(1).lower() not in STYLES + ("none",):
        errors.append(f'report-style "{m.group(1)}" is not one of {", ".join(STYLES)} (or none)')
    if 'data-report-style="magazine"' in html:
        if 'class="cover"' not in html:
            warns.append('magazine style without a <header class="cover">: the page opens without its cover band')
        if 'class="part"' not in html:
            warns.append('magazine style without any <section class="part">: nothing starts a new page in the PDF')
    for i, n in enumerate(s.cols_blocks, 1):
        if n > COLS_MAX_WORDS:
            warns.append(f".cols block {i} holds {n} words; split it near a page each "
                         "(about 600) with a figure between, or on screen the reader scrolls back up")
    if re.search(r"<table(?![^>]*class=)", html) and "table-wrap" not in html:
        warns.append("tables not wrapped in .table-wrap; they may overflow on phones")
    if re.search(r"(?<![-\w])width\s*:\s*(\d{4,}|[89]\d\d)px", html):
        warns.append("fixed width >= 800px found; check phone layout")

    for rx, label in SECRET_PATTERNS:
        if rx.search(html):
            errors.append(f"possible secret in page: {label}")
    ips = sorted({m.group(0) for m in PRIVATE_IP.finditer(html)})
    if ips:
        warns.append(f"private IP addresses present ({', '.join(ips[:5])}); confirm the audience may see them")
    for ph in ("inding phrased as a claim", "Name or role", "paste only the relevant lines",
               "configured author, verbatim", "The result in one paragraph.</b> The conclusion first",
               "what arrives, and from where", "Report Title <em>Here</em>",
               "Title Words · what it is about", "Open on the moment: a scene"):
        if ph in html:
            warns.append(f'template placeholder text still present: "{ph}"')

    return errors, warns


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("page", type=Path)
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument("--raw", action="store_true", help="don't add a missing document skeleton before checking")
    args = ap.parse_args()
    if not args.page.is_file():
        sys.exit(f"ERROR: {args.page} not found")
    html = args.page.read_bytes().decode("utf-8", errors="replace")
    if not args.raw:
        html, added = ensure_skeleton(html, fallback_title=args.page.parent.name or "Report")
        if added:
            print(f"NOTE:  publish will add the document skeleton: {', '.join(added)}")
    errors, warns = check_text(html)
    for e in errors:
        print(f"ERROR: {e}")
    for w in warns:
        print(f"WARN:  {w}")
    if not errors and not warns:
        print("OK: page meets the report contract")
    elif not errors:
        print(f"OK with {len(warns)} warning(s)")
    sys.exit(1 if errors or (args.strict and warns) else 0)


if __name__ == "__main__":
    main()
