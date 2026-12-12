import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inkling.capsule import (
    parse_date, seal_letter, open_letter, new_capsule, Capsule, _now,
)


def test_seal_open_roundtrip():
    payload = seal_letter("hello world", b"pw")
    assert open_letter(payload, b"pw") == "hello world"


def test_wrong_passphrase_fails():
    payload = seal_letter("secret", b"right")
    with pytest.raises(Exception):
        open_letter(payload, b"wrong")


def test_parse_date_naive_becomes_utc():
    dt = parse_date("2030-01-01")
    assert dt.tzinfo is not None
    assert dt.year == 2030


def test_parse_date_with_time():
    dt = parse_date("2030-06-15T12:30:00")
    assert dt.hour == 12


def test_parse_date_bad():
    with pytest.raises(ValueError):
        parse_date("not a date")


def test_new_capsule_sealed_until_date():
    future = (_now() + timedelta(days=30)).isoformat()
    c = new_capsule("t", "letter", future)
    assert not c.is_open()
    with pytest.raises(PermissionError):
        c.read()


def test_new_capsule_open_after_date():
    past = (_now() - timedelta(days=1)).isoformat()
    c = new_capsule("t", "letter", past)
    assert c.is_open()
    assert c.read() == "letter"


def test_capsule_dict_roundtrip():
    future = (_now() + timedelta(days=30)).isoformat()
    c = new_capsule("t", "letter", future, passphrase=b"pw")
    d = c.to_dict()
    c2 = Capsule.from_dict(d, b"pw")
    assert c2.id == c.id
    assert c2.title == c.title
    assert c2.unlock_at == c.unlock_at
    assert c2.payload == c.payload


def test_payload_has_no_plaintext():
    payload = seal_letter("top secret", b"pw")
    assert "top secret" not in str(payload)
