"""Integration test: boot the real web server and exercise the endpoints.

Run directly:     python3 tests/test_server.py
Or under pytest:  python3 -m pytest tests/ -q
"""

import json
import os
import sys
import threading
import time
import unittest
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))          # so `import swift` works
sys.path.insert(0, os.path.join(HERE, "..", "web")) # so `import server` works

import server as srv  # noqa: E402


def _get(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return r.status, r.read().decode()


def _post(url, obj):
    data = json.dumps(obj).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status, r.read().decode()


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = 8399
        srv.SIM = srv.Sim(seed=1, count=120)
        cls.httpd = srv.ThreadingHTTPServer(
            ("127.0.0.1", cls.port), srv.Handler)
        cls.httpd.daemon_threads = True
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        time.sleep(0.3)
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_health(self):
        status, body = _get(self.base + "/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_index(self):
        status, body = _get(self.base + "/")
        self.assertEqual(status, 200)
        self.assertIn("<canvas", body)
        self.assertIn("/stream", body)

    def test_params_roundtrip(self):
        status, _ = _post(self.base + "/params", {"count": 60})
        self.assertEqual(status, 200)
        _, body = _get(self.base + "/health")
        self.assertEqual(json.loads(body)["birds"], 60)

    def test_stream_emits_frames(self):
        # Read a short chunk of the SSE stream and confirm we get frame data.
        req = urllib.request.Request(self.base + "/stream")
        with urllib.request.urlopen(req, timeout=5) as r:
            buf = b""
            start = time.time()
            while time.time() - start < 2.0:
                chunk = r.read(1)
                if not chunk:
                    break
                buf += chunk
                if b"\n\n" in buf:
                    break
        self.assertIn(b"data:", buf)
        line = next(l for l in buf.decode().splitlines() if l.startswith("data:"))
        frame = json.loads(line[len("data:"):].strip())
        self.assertIn("birds", frame)
        self.assertGreater(len(frame["birds"]), 0)

    def test_404(self):
        try:
            _get(self.base + "/nope")
            self.fail("expected 404")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
