"""Core capsule logic: seal, open, date logic, encryption."""

from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

MAGIC = b"INKLING1"
KDF_ITERATIONS = 600_000


def _now() -> datetime:
    return datetime.now(timezone.utc)


def parse_date(s: str) -> datetime:
    """Parse a date string into an aware UTC datetime."""
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            dt = datetime.strptime(s, fmt)
        except ValueError:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    raise ValueError(f"unparseable date: {s!r} (use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)")


def _derive_key(passphrase: bytes, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, iterations=KDF_ITERATIONS, salt=salt)
    return kdf.derive(passphrase)


def seal_letter(plaintext: str, passphrase: bytes, salt: bytes | None = None) -> dict:
    """Encrypt a letter. Returns the capsule payload dict (not yet dated)."""
    if salt is None:
        salt = secrets.token_bytes(16)
    key = _derive_key(passphrase, salt)
    nonce = secrets.token_bytes(12)
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce))
    enc = cipher.encryptor()
    ct = enc.update(plaintext.encode("utf-8")) + enc.finalize()
    return {
        "magic": MAGIC.decode(),
        "salt": salt.hex(),
        "nonce": nonce.hex(),
        "ciphertext": ct.hex(),
        "tag": enc.tag.hex(),
        "kdf": "PBKDF2-HMAC-SHA256",
        "iterations": KDF_ITERATIONS,
    }


def open_letter(payload: dict, passphrase: bytes) -> str:
    """Decrypt a capsule payload. Raises ValueError on wrong passphrase."""
    if payload.get("magic") != MAGIC.decode():
        raise ValueError("not an inkling capsule (bad magic)")
    salt = bytes.fromhex(payload["salt"])
    nonce = bytes.fromhex(payload["nonce"])
    ct = bytes.fromhex(payload["ciphertext"])
    tag = bytes.fromhex(payload["tag"])
    key = _derive_key(passphrase, salt)
    cipher = Cipher(algorithms.AES(key), modes.GCM(nonce, tag))
    dec = cipher.decryptor()
    pt = dec.update(ct) + dec.finalize()
    return pt.decode("utf-8")


@dataclass
class Capsule:
    id: str
    title: str
    created_at: str
    unlock_at: str
    payload: dict
    passphrase: bytes = field(repr=False)

    def is_open(self, now: datetime | None = None) -> bool:
        now = now or _now()
        return now >= parse_date(self.unlock_at)

    def read(self, now: datetime | None = None) -> str:
        if not self.is_open(now):
            raise PermissionError(f"capsule is sealed until {self.unlock_at}")
        return open_letter(self.payload, self.passphrase)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "created_at": self.created_at,
            "unlock_at": self.unlock_at,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, d: dict, passphrase: bytes) -> "Capsule":
        return cls(
            id=d["id"],
            title=d["title"],
            created_at=d["created_at"],
            unlock_at=d["unlock_at"],
            payload=d["payload"],
            passphrase=passphrase,
        )


def new_capsule(title: str, letter: str, unlock_at: str, passphrase: bytes | None = None) -> Capsule:
    unlock = parse_date(unlock_at)
    if passphrase is None:
        passphrase = secrets.token_bytes(32)
    payload = seal_letter(letter, passphrase)
    return Capsule(
        id=secrets.token_hex(8),
        title=title,
        created_at=_now().isoformat(),
        unlock_at=unlock.isoformat(),
        payload=payload,
        passphrase=passphrase,
    )
