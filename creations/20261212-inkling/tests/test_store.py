import sys
from datetime import timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.store import (
    default_dir, ensure_dir, load_key, save_capsule, load_capsule,
    list_capsules, delete_capsule, create_capsule,
)
from inkling.capsule import _now


def test_create_and_list(tmp_path):
    future = (_now() + timedelta(days=30)).isoformat()
    c = create_capsule("t", "letter", future, tmp_path)
    paths = list_capsules(tmp_path)
    assert len(paths) == 1
    key = load_key(tmp_path)
    c2 = load_capsule(paths[0], key)
    assert c2.id == c.id
    assert c2.title == "t"


def test_delete(tmp_path):
    future = (_now() + timedelta(days=30)).isoformat()
    c = create_capsule("t", "letter", future, tmp_path)
    assert delete_capsule(c.id, tmp_path)
    assert not delete_capsule(c.id, tmp_path)
    assert list_capsules(tmp_path) == []


def test_key_file_is_created_and_stable(tmp_path):
    k1 = load_key(tmp_path)
    k2 = load_key(tmp_path)
    assert k1 == k2
    assert (tmp_path / ".inkling-key").exists()


def test_capsule_read_after_unlock(tmp_path):
    past = (_now() - timedelta(days=1)).isoformat()
    c = create_capsule("t", "letter", past, tmp_path)
    key = load_key(tmp_path)
    c2 = load_capsule(tmp_path / "capsules" / f"{c.id}.json", key)
    assert c2.read() == "letter"
