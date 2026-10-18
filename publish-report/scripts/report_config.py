"""Shared configuration for the publish-report scripts.

Precedence (later wins): defaults, ~/.config/publish-report/config.json,
environment (PUBLISH_REPORT_DIR, PUBLISH_REPORT_URL, PUBLISH_REPORT_BIND,
PUBLISH_REPORT_MANAGE_SERVER), then explicit arguments.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlparse

CONFIG_PATH = Path(os.environ.get("PUBLISH_REPORT_CONFIG", "~/.config/publish-report/config.json")).expanduser()
DEFAULTS = {
    # Where report files are written. Any directory the user can read/write.
    "reports_dir": "~/reports",
    # The URL that serves reports_dir. Printed links are base_url + slug + "/".
    "base_url": "http://127.0.0.1:8765/",
    # Address the built-in server binds to. Empty = host from base_url.
    # Use "0.0.0.0" to share on the LAN (base_url should then name this host).
    "bind": "",
    # true: publish starts the built-in server if base_url isn't answering.
    # false: an external server (nginx, Apache, caddy) already serves reports_dir.
    "manage_server": True,
}
ENV = {
    "reports_dir": "PUBLISH_REPORT_DIR",
    "base_url": "PUBLISH_REPORT_URL",
    "bind": "PUBLISH_REPORT_BIND",
    "manage_server": "PUBLISH_REPORT_MANAGE_SERVER",
}


def load_config(dir_override=None, url_override=None):
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.is_file():
        cfg.update({k: v for k, v in json.loads(CONFIG_PATH.read_text()).items() if k in DEFAULTS})
    for key, env in ENV.items():
        if os.environ.get(env) is not None:
            cfg[key] = os.environ[env]
    if dir_override:
        cfg["reports_dir"] = dir_override
    if url_override:
        cfg["base_url"] = url_override

    if isinstance(cfg["manage_server"], str):
        cfg["manage_server"] = cfg["manage_server"].strip().lower() in ("1", "true", "yes", "on")
    cfg["reports_dir"] = Path(os.path.expandvars(str(cfg["reports_dir"]))).expanduser().resolve()
    base = str(cfg["base_url"]).strip()
    cfg["base_url"] = base if base.endswith("/") else base + "/"
    u = urlparse(cfg["base_url"])
    if u.scheme not in ("http", "https") or not u.hostname:
        raise SystemExit(f"ERROR: base_url must be an http(s) URL, got {cfg['base_url']!r}")
    cfg["port"] = u.port or (443 if u.scheme == "https" else 80)
    cfg["url_path"] = u.path  # served path prefix, e.g. "/reports/"
    cfg["bind"] = cfg["bind"] or u.hostname
    return cfg
