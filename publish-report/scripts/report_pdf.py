#!/usr/bin/env python3
"""Render a report page to PDF with a headless Chromium-family browser.

  report_pdf.py PAGE.html [-o OUT.pdf]     # default OUT: PAGE with .pdf suffix
  report_pdf.py --which                    # show which browser would be used

The page is printed in its light theme with every <details> block expanded,
so collapsed evidence still reaches the paper. Scripts run (charts render)
for up to pdf_wait_ms of virtual time before printing.

Browser: config "pdf_browser" / env PUBLISH_REPORT_BROWSER, else the first of
google-chrome(-stable), chromium, chromium-browser, microsoft-edge on PATH,
or a Playwright-downloaded Chromium in ~/.cache/ms-playwright. Non-snap
browsers are preferred; a snap browser is run from a staging folder under
~/snap/<name>/common, the only place it is sure to be able to read and write.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_config import load_config  # noqa: E402

NAMES = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser",
         "microsoft-edge", "microsoft-edge-stable")
PRINT_PREP = """<script>
(function () {
  document.documentElement.setAttribute("data-theme", "light");
  function openAll() { document.querySelectorAll("details").forEach(function (d) { d.open = true; }); }
  openAll(); document.addEventListener("DOMContentLoaded", openAll); window.addEventListener("load", openAll);
})();
</script>"""


def snap_name(path: Path):
    """Snap name if this browser runs confined (a /snap/bin entry or a wrapper script for one)."""
    p = str(path)
    if p.startswith("/snap/"):
        return Path(p).name.split(".")[0]
    try:
        head = path.read_bytes()[:4096].decode("utf-8", "ignore")
    except OSError:
        return None
    m = re.search(r"/snap/bin/([A-Za-z0-9-]+)", head) if head.startswith("#!") else None
    return m.group(1) if m else None


MARGIN_BOX_MIN = 131  # first Chromium with @page margin boxes (running heads, page numbers)
_versions = {}


def browser_major(path: Path):
    if path not in _versions:
        try:
            out = subprocess.run([str(path), "--version"], capture_output=True, text=True, timeout=20).stdout
            m = re.search(r"(\d+)\.\d+\.\d+", out)
            _versions[path] = int(m.group(1)) if m else 0
        except (OSError, subprocess.TimeoutExpired):
            _versions[path] = 0
    return _versions[path]


def find_browser(cfg, margin_boxes=False):
    """The browser to print with. margin_boxes: prefer one that can draw
    running heads and page numbers (Chromium 131+), whatever its rank."""
    explicit = cfg.get("pdf_browser") or ""
    if explicit:
        p = shutil.which(os.path.expanduser(explicit))
        if not p:
            raise SystemExit(f"ERROR: pdf_browser {explicit!r} not found or not executable")
        return Path(p)
    found = [Path(p) for p in (shutil.which(n) for n in NAMES) if p]
    cache = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "~/.cache/ms-playwright")).expanduser()
    found += sorted(cache.glob("chromium-*/chrome-linux*/chrome"), reverse=True)
    found = [p for p in found if os.access(p, os.X_OK)]
    if not found:
        raise SystemExit("ERROR: no Chromium-family browser found for PDF output; install chromium or "
                         "google-chrome, or set \"pdf_browser\" in config.json")
    found = sorted(found, key=lambda p: snap_name(p) is not None)  # stable: keeps preference order
    if margin_boxes:
        for p in found:
            if browser_major(p) >= MARGIN_BOX_MIN:
                return p
        print(f"NOTE:  no Chromium {MARGIN_BOX_MIN}+ found; the PDF has no running head or page numbers",
              file=sys.stderr)
    return found[0]


RUNNING_META_RE = re.compile(r"<meta\b[^>]*\bname\s*=\s*[\"']?running-head[\"']?[^>]*\bcontent\s*=\s*\"([^\"]*)\"", re.I)
TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title\s*>", re.I | re.S)


def running_head(html_text: str):
    """Text for the PDF's running foot: <meta name="running-head">, or for a
    magazine-style page its <title>; None for other pages."""
    m = RUNNING_META_RE.search(html_text)
    if m:
        return html.unescape(m.group(1)).strip() or None
    if 'data-report-style="magazine"' in html_text:
        t = TITLE_RE.search(html_text)
        return html.unescape(t.group(1)).strip() if t else None
    return None


def _css_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def prepare(html_text: str, page_size: str, running=None) -> str:
    style = f"<style>@page {{ size: {page_size}; margin: 14mm; }}"
    if running:
        box = ("font: 700 6.8pt/1 system-ui, 'Helvetica Neue', Arial, sans-serif; letter-spacing: 0.16em; "
               "color: #8a8983; text-transform: uppercase;")
        style += (f"@page {{ margin-bottom: 16mm; @bottom-left {{ content: {_css_string(running)}; {box} }}"
                  f" @bottom-right {{ content: counter(page); {box} font-size: 9pt; color: #1d1d1b; }} }}"
                  "@page :first { @bottom-left { content: none; } @bottom-right { content: none; } }")
    style += "</style>"
    text = re.sub(r"<html\b", '<html data-theme="light"', html_text, count=1, flags=re.I) \
        if not re.search(r"<html\b[^>]*data-theme=", html_text, re.I) else html_text
    m = re.search(r"</head\s*>", text, re.I)
    text = text[:m.start()] + style + text[m.start():] if m else style + text
    m = None
    for m in re.finditer(r"</body\s*>", text, re.I):
        pass
    return text[:m.start()] + PRINT_PREP + text[m.start():] if m else text + PRINT_PREP


def render_pdf(html_text: str, out: Path, cfg=None, timeout=120):
    """Print html_text (a full document) to the PDF file `out`. Returns the browser path used."""
    cfg = cfg or load_config()
    running = running_head(html_text)
    browser = find_browser(cfg, margin_boxes=bool(running))
    snap = snap_name(browser)
    base = None
    if snap:
        base = Path.home() / "snap" / snap / "common"
        base.mkdir(parents=True, exist_ok=True)
    out = Path(out).resolve()
    with tempfile.TemporaryDirectory(prefix="publish-report-pdf-", dir=base) as td:
        work = Path(td)
        src, pdf = work / "page.html", work / "page.pdf"
        src.write_text(prepare(html_text, cfg.get("pdf_page_size") or "Letter", running), encoding="utf-8")
        cmd = [str(browser), "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               "--disable-extensions", f"--user-data-dir={work / 'profile'}", "--no-pdf-header-footer",
               f"--virtual-time-budget={int(cfg.get('pdf_wait_ms') or 5000)}",
               f"--print-to-pdf={pdf}", src.as_uri()]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise SystemExit(f"ERROR: {browser} did not finish printing within {timeout}s")
        if not pdf.is_file() or pdf.stat().st_size == 0:
            tail = "\n".join((r.stderr or r.stdout).strip().splitlines()[-8:])
            raise SystemExit(f"ERROR: {browser} produced no PDF (exit {r.returncode})\n{tail}")
        out.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=".tmp-", suffix=".pdf")
        os.close(fd)
        shutil.copyfile(pdf, tmp)
        os.chmod(tmp, 0o644)
        os.replace(tmp, out)
    return browser


def main():
    ap = argparse.ArgumentParser(description="Render a report page to PDF.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("page", nargs="?", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="output PDF (default: PAGE with .pdf suffix)")
    ap.add_argument("--which", action="store_true", help="print the browser that would be used")
    args = ap.parse_args()
    cfg = load_config()
    if args.which:
        b = find_browser(cfg)
        print(f"{b}{'  (snap: ' + snap_name(b) + ')' if snap_name(b) else ''}")
        return
    if not args.page or not args.page.is_file():
        sys.exit("ERROR: PAGE.html is required and must exist")
    from skeleton import ensure_skeleton
    text, _ = ensure_skeleton(args.page.read_text(encoding="utf-8", errors="replace"),
                              fallback_title=args.page.stem)
    out = args.out or args.page.with_suffix(".pdf")
    render_pdf(text, out, cfg)
    print(f"PDF    {out.resolve()}")


if __name__ == "__main__":
    main()
