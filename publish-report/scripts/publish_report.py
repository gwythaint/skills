#!/usr/bin/env python3
"""Publish a self-contained HTML report to the local reports site and print its URL.

  publish_report.py PAGE.html --slug SLUG [--description TEXT] [--pdf]
  publish_report.py --list
  publish_report.py --fetch SLUG [--out FILE]
  publish_report.py --config            # show the effective configuration
  publish_report.py --rebuild-gallery   # regenerate <reports_dir>/index.html
  publish_report.py --pdf-missing       # make <slug>.pdf for every report without a PDF
  publish_report.py --theme-all         # give every published page a switchable light/dark theme

The page is saved as <reports_dir>/<slug>/index.html and served at
<base_url>/<slug>/. Re-publishing with the same slug replaces it in place.
With --pdf (or "pdf": true in config) a PDF of the page is also saved as
<reports_dir>/<slug>/<slug>.pdf, printed with every <details> expanded.

Configuration (later wins):
  1. defaults: reports_dir=~/artifacts, base_url=http://127.0.0.1:8765/
  2. <skill>/config.json (next to SKILL.md)  {"author": ..., "reports_dir": ..., ...}
  3. ~/.config/publish-report/config.json  same keys
  4. env PUBLISH_REPORT_DIR, PUBLISH_REPORT_URL, PUBLISH_REPORT_AUTHOR, ...
  5. flags --dir, --url
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_config import load_config  # noqa: E402
from skeleton import ensure_skeleton  # noqa: E402
from report_pdf import render_pdf  # noqa: E402
from theme import ensure_theme, theme_dir  # noqa: E402

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")


def die(msg):
    sys.exit(f"ERROR: {msg}")


def page_meta(page: Path, slug: str, description):
    text = page.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"<title>(.*?)</title>", text, re.S | re.I)
    d = re.search(r'<meta\s+name="description"\s+content="(.*?)"', text, re.S | re.I)
    return {
        "slug": slug,
        "title": html.unescape(m.group(1).strip()) if m else slug,
        "description": description or (html.unescape(d.group(1).strip()) if d else ""),
        "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def pdf_for(root: Path, e) -> str:
    """File name of the report's PDF: meta's "pdf" if present, else any *.pdf in its folder."""
    d = root / e["slug"]
    if e.get("pdf") and (d / e["pdf"]).is_file():
        return e["pdf"]
    pdfs = sorted(d.glob("*.pdf"))
    return pdfs[0].name if pdfs else ""


def entries(root: Path):
    out = []
    for p in root.glob("*/meta.json"):
        try:
            e = json.loads(p.read_text())
        except (OSError, ValueError):
            e = {"slug": p.parent.name, "title": p.parent.name}
        e["slug"] = p.parent.name
        e["pdf"] = pdf_for(root, e)
        out.append(e)
    return sorted(out, key=lambda e: e.get("updated", ""), reverse=True)


def gallery_row(e):
    slug = html.escape(e["slug"])
    links = f'<a class="fmt" href="{slug}/">html</a>'
    if e.get("pdf"):
        links += f' <a class="fmt" href="{slug}/{html.escape(e["pdf"])}">pdf</a>'
    return (f'<li><div class="head"><a class="title" href="{slug}/">{html.escape(e.get("title", e["slug"]))}</a>'
            f'<span class="links">{links}</span>'
            f'<span class="date">{html.escape(e.get("updated", "")[:10])}</span></div>'
            f'<p>{html.escape(e.get("description", ""))}</p></li>')


def gallery_html(items):
    return ensure_theme(_gallery_html(items))[0]


def _gallery_html(items):
    rows = "\n".join(gallery_row(e) for e in items) or "<li>No reports yet.</li>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reports</title><meta name="description" content="Index of published reports.">
<style>
:root {{ --bg:#f7f7f5; --surface:#fff; --text:#1d1d1b; --muted:#5f5f5a; --border:#e2e1dc; --accent:#2f5bd3; color-scheme:light; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#141413; --surface:#1e1e1c; --text:#ecebe6; --muted:#a8a7a0; --border:#34332f; --accent:#8aa8ff; color-scheme:dark; }} }}
:root[data-theme="dark"] {{ --bg:#141413; --surface:#1e1e1c; --text:#ecebe6; --muted:#a8a7a0; --border:#34332f; --accent:#8aa8ff; color-scheme:dark; }}
body {{ margin:0; background:var(--bg); color:var(--text); font:16px/1.5 system-ui,sans-serif; }}
main {{ max-width:760px; margin:0 auto; padding:40px 16px; }}
ul {{ list-style:none; padding:0; }}
li {{ background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px 18px; margin:10px 0; }}
a {{ color:var(--accent); text-decoration:none; }}
.head {{ display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 10px; }}
.title {{ font-weight:600; }}
.links {{ display:inline-flex; gap:6px; }}
a.fmt {{ font-size:.78rem; font-weight:500; border:1px solid var(--border); border-radius:999px; padding:0 9px; }}
a.fmt:hover {{ border-color:var(--accent); }}
.date {{ margin-left:auto; color:var(--muted); font-size:.85rem; }}
p {{ margin:4px 0 0; color:var(--muted); font-size:.92rem; }}
</style></head><body><main><h1>Reports</h1><ul>
{rows}
</ul></main></body></html>
"""


def atomic_write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description="Publish a report to the local reports site.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("page", nargs="?", type=Path)
    ap.add_argument("--slug", help="URL-safe id: lowercase letters, digits, hyphens")
    ap.add_argument("--description", help="one-sentence gallery subtitle (defaults to the page's meta description)")
    ap.add_argument("--dir", help="override reports_dir")
    ap.add_argument("--url", help="override base_url")
    pdf = ap.add_mutually_exclusive_group()
    pdf.add_argument("--pdf", dest="pdf", action="store_true", default=None,
                     help="also save a PDF of the page (<slug>/<slug>.pdf)")
    pdf.add_argument("--no-pdf", dest="pdf", action="store_false", help="don't make a PDF even if config says to")
    ap.add_argument("--skip-check", action="store_true", help="don't run check_report.py first")
    ap.add_argument("--no-serve", action="store_true", help="don't start the local server if it is down")
    ap.add_argument("--list", action="store_true", help="list published reports")
    ap.add_argument("--fetch", metavar="SLUG", help="copy a published report's page out for editing")
    ap.add_argument("--out", type=Path, help="output file for --fetch (default ./<slug>.html)")
    ap.add_argument("--config", action="store_true", help="print the effective configuration")
    ap.add_argument("--rebuild-gallery", action="store_true", help="regenerate the gallery index.html")
    ap.add_argument("--theme-all", action="store_true",
                    help="give every published page and stylesheet a switchable light/dark theme")
    ap.add_argument("--pdf-missing", action="store_true",
                    help="make <slug>.pdf for each published report that has no PDF, then rebuild the gallery")
    args = ap.parse_args()

    cfg = load_config(args.dir, args.url)
    root, base = cfg["reports_dir"], cfg["base_url"]

    if args.config:
        print(json.dumps({k: str(v) for k, v in cfg.items()}, indent=2))
        return
    if args.rebuild_gallery:
        atomic_write(root / "index.html", gallery_html(entries(root)).encode())
        print(f"Rebuilt gallery {root / 'index.html'}  ({base})")
        return
    if args.theme_all:
        n = 0
        for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            for rel, changes in theme_dir(d).items():
                n += 1
                print(f"THEMED {d.name}/{rel}: {'; '.join(changes)}")
        for page in sorted(root.glob("*.html")):
            if page.name == "index.html":
                continue
            text = page.read_text(encoding="utf-8", errors="replace")
            new, changes = ensure_theme(text)
            if changes:
                atomic_write(page, new.encode("utf-8"))
                n += 1
                print(f"THEMED {page.name}: {'; '.join(changes)}")
        atomic_write(root / "index.html", gallery_html(entries(root)).encode())
        print(f"Themed {n} file(s); rebuilt gallery {root / 'index.html'}")
        return
    if args.pdf_missing:
        failed = 0
        for e in entries(root):
            if e["pdf"] or not (root / e["slug"] / "index.html").is_file():
                continue
            out = root / e["slug"] / f"{e['slug']}.pdf"
            try:
                render_pdf((root / e["slug"] / "index.html").read_text(encoding="utf-8", errors="replace"), out, cfg)
            except SystemExit as err:
                failed += 1
                print(f"FAIL   {e['slug']}: {err}")
                continue
            mp = root / e["slug"] / "meta.json"
            try:
                m = json.loads(mp.read_text())
            except (OSError, ValueError):
                m = {"slug": e["slug"], "title": e.get("title", e["slug"])}
            m["pdf"] = out.name
            atomic_write(mp, json.dumps(m, indent=2).encode())
            print(f"PDF    {base}{e['slug']}/{out.name}", flush=True)
        atomic_write(root / "index.html", gallery_html(entries(root)).encode())
        print(f"Rebuilt gallery {root / 'index.html'}")
        sys.exit(1 if failed else 0)
    if args.list:
        for e in entries(root):
            print(f"{e.get('updated', '')[:16]:16}  {base}{e['slug']}/  {e.get('title', '')}")
        return
    if args.fetch:
        src = root / args.fetch / "index.html"
        if not src.is_file():
            die(f"no report '{args.fetch}' in {root}")
        out = args.out or Path(f"{args.fetch}.html")
        shutil.copyfile(src, out)
        print(f"Fetched {args.fetch} -> {out}")
        return

    if not args.page or not args.page.is_file():
        die("PAGE.html is required and must exist")
    if not args.slug or not SLUG_RE.match(args.slug):
        die("--slug is required: lowercase letters, digits and hyphens, max 80 chars")

    here = Path(__file__).resolve().parent
    page_text, added = ensure_skeleton(args.page.read_bytes().decode("utf-8", errors="replace"),
                                       fallback_title=args.slug)
    if added:
        print(f"NOTE:  added the document skeleton: {', '.join(added)}")

    with tempfile.TemporaryDirectory() as td:
        staged = Path(td, "index.html")
        staged.write_text(page_text, encoding="utf-8")
        if not args.skip_check:
            r = subprocess.run([sys.executable, str(here / "check_report.py"), str(staged)],
                               text=True, capture_output=True)
            print(r.stdout, end="")
            if r.returncode != 0:
                die("page failed the report check; fix the errors above (or pass --skip-check)")
        meta = page_meta(staged, args.slug, args.description)

    author = cfg["author"]
    if not author:
        print("WARN:  no author configured; set \"author\" in the skill's config.json")
    elif html.escape(author, quote=False) not in page_text and author not in page_text:
        print(f"WARN:  configured author {author!r} does not appear in the page")
    meta["author"] = author

    want_pdf = cfg["pdf"] if args.pdf is None else args.pdf
    pdf_path = root / args.slug / f"{args.slug}.pdf"
    if want_pdf:
        browser = render_pdf(page_text, pdf_path, cfg)  # before the HTML: a failure publishes nothing
        meta["pdf"] = pdf_path.name
        print(f"PDF    {pdf_path}  (printed with {browser.name})")
    elif pdf_path.is_file():
        pdf_path.unlink()
        print(f"NOTE:  removed the previous {pdf_path.name}; it no longer matched the page (pass --pdf to rebuild it)")

    atomic_write(root / args.slug / "index.html", page_text.encode("utf-8"))
    atomic_write(root / args.slug / "meta.json", json.dumps(meta, indent=2).encode())
    themed = theme_dir(root / args.slug, skip=[root / args.slug / "index.html"])
    if themed:
        print(f"NOTE:  gave {len(themed)} other file(s) in {args.slug}/ a switchable light/dark theme")
    atomic_write(root / "index.html", gallery_html(entries(root)).encode())

    url = f"{base}{args.slug}/"
    print(f"Saved  {root / args.slug / 'index.html'}")

    if cfg["manage_server"] and not args.no_serve:
        srv = [sys.executable, str(here / "serve_reports.py")]
        if args.dir:
            srv += ["--dir", args.dir]
        if args.url:
            srv += ["--url", args.url]
        r = subprocess.run(srv + ["start"], text=True, capture_output=True)
        msg = (r.stdout or r.stderr).strip()
        if msg:
            print(msg)
        if r.returncode != 0:
            print(f"WARN: server not running; the file is saved but {url} won't load until it is")
    print(f"Published {meta['title']}: {url}")
    if want_pdf:
        print(f"PDF:      {url}{pdf_path.name}")


if __name__ == "__main__":
    main()
