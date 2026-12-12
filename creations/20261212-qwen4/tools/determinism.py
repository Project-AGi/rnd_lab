#!/usr/bin/env python3
"""determinism.py — the same command must give the same sheet, twice.

Renders each machine twice through the CLI and compares the PNG bytes.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(__file__), "..")


def digest(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main() -> int:
    cases = [
        ("press", ["--size", "64"]),
        ("rain", ["--size", "64", "--seed", "5"]),
        ("water", ["--size", "64", "--seed", "5"]),
        ("decay", ["--size", "64", "--seed", "5"]),
        ("swarm", ["--size", "64", "--seed", "5"]),
        ("specimen", ["--size", "64", "--seed", "5"]),
    ]
    failures = 0
    with tempfile.TemporaryDirectory() as directory:
        for name, extra in cases:
            paths = []
            for index in (0, 1):
                path = os.path.join(directory, f"{name}{index}.png")
                result = subprocess.run(
                    [sys.executable, os.path.join(ROOT, "kloise.py"), name, "grace", "--out", path, "--quiet"]
                    + extra,
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                )
                if result.returncode != 0:
                    print(f"  {name:<6} FAILED to run: {result.stderr.strip()[:120]}")
                    failures += 1
                    paths = None
                    break
                paths.append(path)
            if paths is None:
                continue
            a, b = digest(paths[0]), digest(paths[1])
            same = a == b
            print(f"  {name:<6} {'stable' if same else 'DIFFERS'}  {a[:16]}")
            if not same:
                failures += 1

    if failures:
        print(f"\n{failures} determinism failure(s)")
        return 1
    print("\nevery machine is reproducible")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
