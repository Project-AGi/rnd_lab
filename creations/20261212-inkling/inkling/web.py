"""Local web dashboard: list capsules, create one, open one."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from .capsule import parse_date, _now
from .store import default_dir, ensure_dir, load_key, list_capsules, load_capsule, create_capsule, delete_capsule

HTML_HEAD = """<!doctype html><html><head><meta charset=utf-8><title>inkling</title>
<style>
body{font-family:Georgia,serif;max-width:720px;margin:40px auto;padding:0 20px;background:#faf6ef;color:#2b2118}
h1{font-size:2.2em;margin-bottom:0}
.sub{color:#7a6a58;margin-top:4px}
.capsule{border:1px solid #e3d9c8;border-radius:10px;padding:14px 16px;margin:12px 0;background:#fff}
.capsule h3{margin:0 0 6px;font-size:1.15em}
.meta{color:#7a6a58;font-size:0.9em}
.open{color:#1a7f3c;font-weight:bold}
.sealed{color:#b3541e;font-weight:bold}
form{display:flex;gap:8px;flex-wrap:wrap;margin:20px 0}
input,textarea{font-family:inherit;padding:8px;border:1px solid #d8cdb8;border-radius:6px}
button{font-family:inherit;padding:8px 16px;border:0;border-radius:6px;background:#2b2118;color:#faf6ef;cursor:pointer}
.letter{white-space:pre-wrap;background:#f3ede0;border-radius:8px;padding:14px;margin:10px 0}
.small{font-size:0.85em;color:#7a6a58}
</style></head><body>"""

HTML_FOOT = "</body></html>"


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _page(title: str, body: str) -> bytes:
    return (HTML_HEAD + f"<h1>{_esc(title)}</h1>" + body + HTML_FOOT).encode()


def _list_page(root: Path) -> bytes:
    key = load_key(root)
    now = _now()
    paths = list_capsules(root)
    rows = []
    for p in paths:
        c = load_capsule(p, key)
        status = "OPEN" if c.is_open(now) else "sealed"
        cls = "open" if status == "OPEN" else "sealed"
        unlock = parse_date(c.unlock_at)
        days = (unlock - now).days
        rows.append(
            f'<div class="capsule"><h3>{_esc(c.title)}</h3>'
            f'<div class="meta"><span class="{cls}">{status}</span> · unlocks {_esc(c.unlock_at)} ({days}d) · id {_esc(c.id)}</div>'
            f'<div class="small"><a href="/open/{_esc(c.id)}">read</a> · <a href="/delete/{_esc(c.id)}">delete</a></div></div>'
        )
    body = "<h2>Capsules</h2>"
    if rows:
        body += "".join(rows)
    else:
        body += "<p>No capsules yet. Seal one below.</p>"
    body += """
<h2>Seal a new capsule</h2>
<form method="post" action="/new">
  <input name="title" placeholder="title" required>
  <input name="unlock" placeholder="YYYY-MM-DD" required>
  <textarea name="letter" rows="5" placeholder="your letter…" required></textarea>
  <button type="submit">Seal</button>
</form>
<p class="small">Letters are encrypted at rest with PBKDF2-HMAC-SHA256 + AES-256-GCM. The key lives in <code>.inkling-key</code> in the capsule directory.</p>
"""
    return _page("inkling", body)


def _open_page(root: Path, capsule_id: str) -> bytes:
    key = load_key(root)
    path = root / "capsules" / f"{capsule_id}.json"
    if not path.exists():
        return _page("not found", f"<p>Capsule <code>{_esc(capsule_id)}</code> not found.</p><p><a href='/'>back</a></p>")
    c = load_capsule(path, key)
    now = _now()
    if not c.is_open(now):
        return _page(c.title, f"<p class='sealed'>Sealed until {_esc(c.unlock_at)}.</p><p><a href='/'>back</a></p>")
    try:
        letter = c.read()
    except Exception as e:
        return _page(c.title, f"<p class='sealed'>Could not decrypt: {_esc(str(e))}</p><p><a href='/'>back</a></p>")
    return _page(c.title, f"<div class='letter'>{_esc(letter)}</div><p><a href='/'>back</a></p>")


def make_handler(root: Path):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body: bytes, status: int = 200, content_type: str = "text/html; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/":
                self._send(_list_page(root))
                return
            if u.path.startswith("/open/"):
                self._send(_open_page(root, u.path.split("/", 2)[2]))
                return
            if u.path.startswith("/delete/"):
                cid = u.path.split("/", 2)[2]
                delete_capsule(cid, root)
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
                return
            self._send(b"<h1>not found</h1>", 404)

        def do_POST(self):
            u = urlparse(self.path)
            if u.path == "/new":
                n = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(n).decode("utf-8")
                form = parse_qs(body)
                title = form.get("title", [""])[0].strip()
                unlock = form.get("unlock", [""])[0].strip()
                letter = form.get("letter", [""])[0]
                if not title or not unlock or not letter:
                    self._send(_page("error", "<p>title, unlock and letter are required.</p><p><a href='/'>back</a></p>"), 400)
                    return
                try:
                    capsule = create_capsule(title, letter, unlock, root)
                except ValueError as e:
                    self._send(_page("error", f"<p>{_esc(str(e))}</p><p><a href='/'>back</a></p>"), 400)
                    return
                self.send_response(303)
                self.send_header("Location", f"/open/{capsule.id}")
                self.end_headers()
                return
            self._send(b"<h1>not found</h1>", 404)

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8787, home: Path | None = None):
    root = home or default_dir()
    ensure_dir(root)
    load_key(root)
    handler = make_handler(root)
    server = ThreadingHTTPServer((host, port), handler)
    print(f"inkling dashboard on http://{host}:{port}  (home: {root})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
