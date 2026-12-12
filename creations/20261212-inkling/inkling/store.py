"""Local capsule storage: a directory of JSON files + a key file."""

from __future__ import annotations

import json
import os
import secrets
from pathlib import Path

from .capsule import Capsule, new_capsule

KEY_FILE = ".inkling-key"
CAPSULES_DIR = "capsules"


def default_dir() -> Path:
    env = os.environ.get("INKLING_HOME")
    if env:
        return Path(env)
    return Path.home() / ".inkling"


def ensure_dir(root: Path) -> Path:
    (root / CAPSULES_DIR).mkdir(parents=True, exist_ok=True)
    return root


def load_key(root: Path) -> bytes:
    key_path = root / KEY_FILE
    if key_path.exists():
        return bytes.fromhex(key_path.read_text().strip())
    root.mkdir(parents=True, exist_ok=True)
    key = secrets.token_bytes(32)
    key_path.write_text(key.hex())
    os.chmod(key_path, 0o600)
    return key


def save_capsule(capsule: Capsule, root: Path) -> Path:
    ensure_dir(root)
    path = root / CAPSULES_DIR / f"{capsule.id}.json"
    path.write_text(json.dumps(capsule.to_dict(), indent=2))
    return path


def load_capsule(path: Path, passphrase: bytes) -> Capsule:
    d = json.loads(path.read_text())
    return Capsule.from_dict(d, passphrase)


def list_capsules(root: Path) -> list[Path]:
    d = root / CAPSULES_DIR
    if not d.exists():
        return []
    return sorted(d.glob("*.json"))


def delete_capsule(capsule_id: str, root: Path) -> bool:
    path = root / CAPSULES_DIR / f"{capsule_id}.json"
    if path.exists():
        path.unlink()
        return True
    return False


def create_capsule(title: str, letter: str, unlock_at: str, root: Path | None = None) -> Capsule:
    root = root or default_dir()
    ensure_dir(root)
    key = load_key(root)
    # derive a per-capsule passphrase from the master key + capsule id
    capsule = new_capsule(title, letter, unlock_at, passphrase=key)
    save_capsule(capsule, root)
    return capsule
