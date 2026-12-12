"""swift web server — a thin SSE feed over the deterministic engine.

The server owns the clock: while a client has the stream open, it steps the
flock at a target frame rate and pushes each frame as a Server-Sent Event.
The browser is a pure renderer; it sends parameter changes back over POST.

Run:
    python3 web/server.py
    → open http://localhost:8137/

Endpoints:
    GET  /           the renderer (index.html)
    GET  /stream     SSE frame stream (drives the simulation)
    GET  /health     liveness
    POST /params     update params / reset the flock
    POST /predator   set (or clear) the predator position
"""

from __future__ import annotations

import json
import os
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# allow `import swift` when run as a script from the web/ dir
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from swift.core import Flock, Params, Vec2  # noqa: E402

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PORT = 8137
TARGET_FPS = 60.0

# Parameters the client is allowed to tune at runtime.
TUNABLE = {
    "count", "perception", "separation_radius", "sep_weight", "ali_weight",
    "coh_weight", "max_speed", "min_speed", "max_force", "predator_avoid",
    "predator_radius", "wind", "edge_margin", "edge_weight",
}


class Sim:
    """Thread-safe wrapper around a Flock plus its runtime state."""

    def __init__(self, seed: int = 0, count: int = 220):
        self.lock = threading.Lock()
        self.seed = seed
        self.fps = TARGET_FPS
        self.flock = Flock(Params(count=count), seed=seed)

    def set_params(self, patch: dict) -> None:
        with self.lock:
            count_changed = "count" in patch and patch["count"] != self.flock.params.count
            for k, v in patch.items():
                if k in TUNABLE:
                    setattr(self.flock.params, k, v)
            if count_changed:
                # changing the population requires a fresh, seeded layout
                self.flock.reset(seed=self.seed)

    def set_predator(self, pos) -> None:
        with self.lock:
            self.flock.set_predator(pos)

    def reset(self, seed: int | None = None) -> None:
        with self.lock:
            if seed is not None:
                self.seed = seed
            self.flock.reset(seed=self.seed)

    def frame(self) -> dict:
        """Step once and return a lean JSON-serialisable frame.

        Positions are rounded to the nearest world unit (enough for rendering)
        and tagged with the bird index so the client can draw velocity streaks.
        """
        with self.lock:
            self.flock.step()
            pts = self.flock.snapshot()
            return {
                "birds": [[round(x), round(y), i] for i, (x, y) in enumerate(pts)],
                "predator": (self.flock.predator.as_tuple()
                             if self.flock.predator else None),
            }


SIM = Sim()


class Handler(BaseHTTPRequestHandler):
    server_version = "swift/0.1"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    # -- helpers ----------------------------------------------------------- #
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            return json.loads(raw.decode() or "{}")
        except Exception:
            return {}

    # -- routes ------------------------------------------------------------ #
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(WEB_DIR, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/health":
            self._json({"ok": True, "birds": SIM.flock.params.count})
        elif path == "/stream":
            self._stream()
        else:
            self._json({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        body = self._read_body()
        if path == "/params":
            SIM.set_params(body)
            self._json({"ok": True})
        elif path == "/predator":
            pos = body.get("pos")
            SIM.set_predator(Vec2(*pos) if pos else None)
            self._json({"ok": True})
        elif path == "/reset":
            SIM.reset(body.get("seed"))
            self._json({"ok": True})
        else:
            self._json({"ok": False, "error": "not found"}, 404)

    # -- the SSE loop (this thread is the simulation clock) ----------------- #
    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        interval = 1.0 / SIM.fps
        try:
            while True:
                t0 = time.perf_counter()
                frame = SIM.frame()
                self.wfile.write(b"data: " + json.dumps(frame).encode() + b"\n\n")
                self.wfile.flush()
                elapsed = time.perf_counter() - t0
                if elapsed < interval:
                    time.sleep(interval - elapsed)
        except (BrokenPipeError, ConnectionResetError):
            return
        except OSError:
            return


def main():
    port = int(os.environ.get("PORT", DEFAULT_PORT))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True

    def _sig(_signum, _frame):
        raise SystemExit

    signal.signal(signal.SIGINT, _sig)
    signal.signal(signal.SIGTERM, _sig)

    print(f"swift — murmuration engine")
    print(f"  open  http://localhost:{port}/")
    print(f"  birds {SIM.flock.params.count}   seed {SIM.seed}   target {TARGET_FPS:.0f} fps")
    print(f"  (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except SystemExit:
        print("\nstopping.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
