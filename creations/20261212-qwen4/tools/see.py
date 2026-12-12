#!/usr/bin/env python3
"""inspect.py — render a machine and show its ink shape, contrast-normalised.

The paper fibre and the pale ink both sit near white, so a naive view shows
nothing. This stretches the surface between its own min and max so the ink
reads, which is how I judge composition when I cannot see the PNG.

Usage: python3 tools/see.py press "grace" [--width W] [--height H] [--size S]
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kloise.machines import MACHINES, MachineParams  # noqa: E402

RAMP = " .:-=+*#%@"


def normalise(surface: np.ndarray) -> np.ndarray:
    s = np.asarray(surface, dtype=np.float32)
    if s.ndim == 3:
        s = s @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    lo, hi = float(s.min()), float(s.max())
    if hi - lo < 1e-6:
        return np.zeros_like(s)
    return np.clip((hi - s) / (hi - lo), 0.0, 1.0)


def art(surface: np.ndarray, cols: int = 100) -> str:
    s = normalise(surface)
    h, w = s.shape
    rows = max(1, int(cols * h / max(w, 1) * 0.45))
    ys = np.clip((np.arange(rows) * h // rows), 0, h - 1)
    xs = np.clip((np.arange(cols) * w // cols), 0, w - 1)
    block = s[np.ix_(ys, xs)]
    idx = np.clip((block * (len(RAMP) - 1) + 0.5).astype(int), 0, len(RAMP) - 1)
    return "\n".join("".join(RAMP[i] for i in row) for row in idx)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("machine", nargs="?", default="press")
    ap.add_argument("text", nargs="?", default="grace")
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--size", type=float, default=90.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ink", type=float, default=0.95)
    ap.add_argument("--fiber", type=float, default=0.0)
    ap.add_argument("--cols", type=int, default=100)
    args = ap.parse_args()

    profiles = {
        "press": (900, 420),
        "rain": (900, 620),
        "water": (900, 520),
        "decay": (900, 300),
        "swarm": (900, 520),
        "stack": (900, 620),
        "specimen": (1000, 640),
    }
    default_width, default_height = profiles.get(args.machine, (900, 500))
    width = args.width or default_width
    height = args.height or default_height

    params = MachineParams(size=args.size, seed=args.seed, ink=args.ink, fiber=args.fiber)
    frame = MACHINES[args.machine][0](args.text, params=params, width=width, height=height)
    print(frame.describe())
    print(art(frame.paper.surface, cols=args.cols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
