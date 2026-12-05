"""Shared configuration for the publish-report scripts.

Precedence (later wins): defaults, <skill>/config.json (next to SKILL.md),
~/.config/publish-report/config.json, environment (PUBLISH_REPORT_DIR,
PUBLISH_REPORT_URL, PUBLISH_REPORT_BIND, PUBLISH_REPORT_MANAGE_SERVER,
PUBLISH_REPORT_AUTHOR, PUBLISH_REPORT_PDF, PUBLISH_REPORT_BROWSER), then
explicit arguments.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlparse

SKILL_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"
CONFIG_PATH = Path(os.environ.get("PUBLISH_REPORT_CONFIG", "~/.config/publish-report/config.json")).expanduser()
DEFAULTS = {
    # Where report files are written. Any directory the user can read/write.
    "reports_dir": "~/artifacts",
    # The URL that serves reports_dir. Printed links are base_url + slug + "/".
    "base_url": "http://127.0.0.1:8765/",
    # Address the built-in server binds to. Empty = host from base_url.
    # Use "0.0.0.0" to share on the LAN (base_url should then name this host).
    "bind": "",
    # true: publish starts the built-in server if base_url isn't answering.
    # false: an external server (nginx, Apache, caddy) already serves reports_dir.
    "manage_server": True,
    # Text for the Author item in each report's header meta row, used verbatim.
    # Empty = not configured yet (the agent asks the user and saves it).
    "author": "",
    # Default report style when a page names none: "classic" (single column,
    # summary box and tiles), "brief" (figures between two-column text) or
    # "magazine" (cover band, serif columns, parts, sidebars).
    "style": "brief",
    # true: every publish also writes <slug>/<slug>.pdf (same as --pdf).
    "pdf": False,
    # Chromium-family browser used to print PDFs. Empty = auto-detect.
    "pdf_browser": "",
    # CSS @page size for PDFs: "Letter", "A4", "Letter landscape", ...
    "pdf_page_size": "Letter",
    # Virtual time (ms) the page's scripts get to render charts before printing.
    "pdf_wait_ms": 5000,
}
ENV = {
    "reports_dir": "PUBLISH_REPORT_DIR",
    "base_url": "PUBLISH_REPORT_URL",
    "bind": "PUBLISH_REPORT_BIND",
    "manage_server": "PUBLISH_REPORT_MANAGE_SERVER",
    "author": "PUBLISH_REPORT_AUTHOR",
    "pdf": "PUBLISH_REPORT_PDF",
    "pdf_browser": "PUBLISH_REPORT_BROWSER",
    "style": "PUBLISH_REPORT_STYLE",
}


def load_config(dir_override=None, url_override=None):
    cfg = dict(DEFAULTS)
    for path in (SKILL_CONFIG_PATH, CONFIG_PATH):
        if path.is_file():
            try:
                data = json.loads(path.read_text())
            except ValueError as e:
                raise SystemExit(f"ERROR: {path} is not valid JSON: {e}")
            cfg.update({k: v for k, v in data.items() if k in DEFAULTS})
    for key, env in ENV.items():
        if os.environ.get(env) is not None:
            cfg[key] = os.environ[env]
    if dir_override:
        cfg["reports_dir"] = dir_override
    if url_override:
        cfg["base_url"] = url_override

    for key in ("manage_server", "pdf"):
        if isinstance(cfg[key], str):
            cfg[key] = cfg[key].strip().lower() in ("1", "true", "yes", "on")
    try:
        cfg["pdf_wait_ms"] = int(cfg["pdf_wait_ms"])
    except (TypeError, ValueError):
        raise SystemExit(f"ERROR: pdf_wait_ms must be a number of milliseconds, got {cfg['pdf_wait_ms']!r}")
    cfg["reports_dir"] = Path(os.path.expandvars(str(cfg["reports_dir"]))).expanduser().resolve()
    base = str(cfg["base_url"]).strip()
    cfg["base_url"] = base if base.endswith("/") else base + "/"
    u = urlparse(cfg["base_url"])
    if u.scheme not in ("http", "https") or not u.hostname:
        raise SystemExit(f"ERROR: base_url must be an http(s) URL, got {cfg['base_url']!r}")
    cfg["port"] = u.port or (443 if u.scheme == "https" else 80)
    cfg["url_path"] = u.path  # served path prefix, e.g. "/reports/"
    cfg["bind"] = cfg["bind"] or u.hostname
    cfg["author"] = str(cfg["author"]).strip()
    return cfg
