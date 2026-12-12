import sys
from datetime import timedelta
from http.client import HTTPConnection
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.web import make_handler
from inkling.store import create_capsule
from inkling.capsule import _now
from http.server import ThreadingHTTPServer
import threading


@pytest.fixture
def server(tmp_path):
    handler = make_handler(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield srv, tmp_path
    srv.shutdown()
    srv.server_close()


def _get(srv, path):
    port = srv.server_address[1]
    conn = HTTPConnection("127.0.0.1", port)
    conn.request("GET", path)
    resp = conn.getresponse()
    body = resp.read().decode()
    conn.close()
    return resp.status, body


def _post(srv, path, body):
    port = srv.server_address[1]
    conn = HTTPConnection("127.0.0.1", port)
    conn.request("POST", path, body, {"Content-Type": "application/x-www-form-urlencoded"})
    resp = conn.getresponse()
    b = resp.read().decode()
    conn.close()
    return resp.status, resp.headers.get("Location"), b


def test_list_page_empty(server):
    srv, _ = server
    status, body = _get(srv, "/")
    assert status == 200
    assert "No capsules yet" in body


def test_create_via_post(server):
    srv, tmp_path = server
    future = (_now() + timedelta(days=30)).strftime("%Y-%m-%d")
    status, loc, _ = _post(srv, "/new", f"title=t&unlock={future}&letter=hello")
    assert status == 303
    assert loc.startswith("/open/")
    status, body = _get(srv, "/")
    assert "sealed" in body


def test_open_page_sealed(server):
    srv, tmp_path = server
    future = (_now() + timedelta(days=30)).isoformat()
    c = create_capsule("t", "letter", future, tmp_path)
    status, body = _get(srv, f"/open/{c.id}")
    assert status == 200
    assert "Sealed until" in body


def test_open_page_unlocked(server):
    srv, tmp_path = server
    past = (_now() - timedelta(days=1)).isoformat()
    c = create_capsule("t", "letter", past, tmp_path)
    status, body = _get(srv, f"/open/{c.id}")
    assert status == 200
    assert "letter" in body


def test_delete_via_get(server):
    srv, tmp_path = server
    future = (_now() + timedelta(days=30)).isoformat()
    c = create_capsule("t", "letter", future, tmp_path)
    status, _ = _get(srv, f"/delete/{c.id}")
    assert status == 303
    status, body = _get(srv, "/")
    assert "No capsules yet" in body
