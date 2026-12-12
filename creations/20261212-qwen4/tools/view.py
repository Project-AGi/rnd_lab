#!/usr/bin/env python3
"""view.py — inspect a rendered PNG numerically and as a coarse block map.

Usage: python3 tools/view.py path.png [--rows N]

Prints size, lightness histogram, ink coverage at several thresholds, and a
row-by-row block map built from 10 grey levels. This is how I check a frame
when I cannot see it.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), ".."))
from kloise.paper import load_surface  # noqa: E402

GREY = " .:-=+*#%@"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("--rows", type=int, default=30)
    args = ap.parse_args()

    s = np.asarray(load_surface(args.path), dtype=np.float32)
    if s.ndim == 3:
        s = s @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    h, w = s.shape
    print(f"{args.path}  {w}x{h}  min={s.min():.3f} max={s.max():.3f} mean={s.mean():.3f}")
    for t in (0.2, 0.35, 0.5, 0.65, 0.8):
        print(f"  coverage<{t:.2f}: {float((s < t).mean()):.4f}")
    hist, edges = np.histogram(s, bins=10, range=(0.0, 1.0))
    total = max(hist.sum(), 1)
    print("  histogram:", " ".join(f"{v / total:.3f}" for v in hist))

    rows = min(args.rows, h)
    cols = max(1, int(rows * w / h * 0.5))
    ys = np.clip((np.arange(rows) * h // rows), 0, h - 1)
    xs = np.clip((np.arange(cols) * w // cols), 0, w - 1)
    block = s[np.ix_(ys, xs)]
    idx = np.clip(((1.0 - block) * (len(GREY) - 1) + 0.5).astype(int), 0, len(GREY) - 1)
    print("  block map:")
    for row in idx:
        print("   " + "".join(GREY[i] for i in row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
