#!/usr/bin/env python3
"""Run the local web server that serves the reports directory.

  serve_reports.py start     # start in the background if not already answering (idempotent)
  serve_reports.py status
  serve_reports.py stop
  serve_reports.py run       # foreground, for systemd --user or debugging

Serves <reports_dir> at <base_url> (both from report_config). A base_url with
a path, e.g. http://127.0.0.1:8765/reports/, is honoured: requests outside
that prefix get 404. Static files only; no directory listings, no uploads.
"""
import argparse
import functools
import http.client
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_config import load_config  # noqa: E402

STATE_DIR = Path(os.environ.get("XDG_STATE_HOME", "~/.local/state")).expanduser() / "publish-report"


def pidfile(cfg):
    return STATE_DIR / f"server-{cfg['port']}.pid"


def answering(cfg, timeout=1.0):
    try:
        with urllib.request.urlopen(cfg["base_url"], timeout=timeout) as r:
            return r.status < 500
    except urllib.error.HTTPError as e:
        return e.code < 500
    except (OSError, http.client.HTTPException):
        return False


def port_taken(cfg):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((cfg["bind"] if cfg["bind"] != "0.0.0.0" else "127.0.0.1", cfg["port"])) == 0


class Handler(SimpleHTTPRequestHandler):
    prefix = "/"

    def translate_path(self, path):
        if not path.startswith(self.prefix):
            return ""
        return super().translate_path("/" + path[len(self.prefix):])

    def list_directory(self, path):  # never expose raw directory listings
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def run_foreground(cfg):
    root = cfg["reports_dir"]
    root.mkdir(parents=True, exist_ok=True)
    Handler.prefix = cfg["url_path"]
    handler = functools.partial(Handler, directory=str(root))
    httpd = ThreadingHTTPServer((cfg["bind"], cfg["port"]), handler)
    print(f"Serving {root} at {cfg['base_url']} (bound to {cfg['bind']}:{cfg['port']})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


def start(cfg, argv_extra):
    if answering(cfg):
        print(f"Server already answering at {cfg['base_url']}")
        return 0
    if cfg["base_url"].startswith("https://"):
        print("ERROR: the built-in server is http only; serve https with an external server "
              "and set manage_server=false", file=sys.stderr)
        return 1
    if port_taken(cfg):
        print(f"ERROR: port {cfg['port']} is in use by something that isn't serving reports; "
              f"pick another port in base_url (config file or PUBLISH_REPORT_URL)", file=sys.stderr)
        return 1
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    log = open(STATE_DIR / f"server-{cfg['port']}.log", "ab")
    proc = subprocess.Popen([sys.executable, __file__, *argv_extra, "run"],
                            stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    pidfile(cfg).write_text(str(proc.pid))
    for _ in range(30):
        if answering(cfg, timeout=0.3):
            print(f"Started server (pid {proc.pid}) serving {cfg['reports_dir']} at {cfg['base_url']}")
            return 0
        if proc.poll() is not None:
            break
        time.sleep(0.1)
    print(f"ERROR: server did not come up; see {log.name}", file=sys.stderr)
    return 1


def stop(cfg):
    pf = pidfile(cfg)
    if not pf.is_file():
        print("No server started by this tool on that port")
        return 0
    pid = int(pf.read_text())
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Stopped server pid {pid}")
    except ProcessLookupError:
        print(f"Server pid {pid} was not running")
    pf.unlink(missing_ok=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("action", choices=["start", "status", "stop", "run"])
    ap.add_argument("--dir", help="override reports_dir")
    ap.add_argument("--url", help="override base_url")
    args = ap.parse_args()
    cfg = load_config(args.dir, args.url)
    extra = (["--dir", args.dir] if args.dir else []) + (["--url", args.url] if args.url else [])

    if args.action == "run":
        run_foreground(cfg)
        return 0
    if args.action == "start":
        return start(cfg, extra)
    if args.action == "stop":
        return stop(cfg)
    up = answering(cfg)
    print(f"{'UP' if up else 'DOWN'}  {cfg['base_url']}  ->  {cfg['reports_dir']}")
    return 0 if up else 1


if __name__ == "__main__":
    sys.exit(main())
