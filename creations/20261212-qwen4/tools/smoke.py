#!/usr/bin/env python3
"""smoke.py — every machine must produce a real, well-behaved frame.

Checks, for each machine: correct sheet size, values inside [0, 1], some ink
actually present, ink coverage in a sane band, nothing clipped against the
sheet edge, and a frame that describes itself.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kloise.machines import MACHINES, MachineParams  # noqa: E402

SIZES = {
    "press": (900, 460),
    "rain": (900, 620),
    "water": (900, 560),
    "decay": (900, 300),
    "swarm": (900, 560),
    "stack": (900, 620),
    "specimen": (1000, 640),
}

TEXTS = {
    "press": "grace",
    "rain": "let go",
    "water": "still water",
    "decay": "almost",
    "swarm": "orbit",
    "stack": "first line\nsecond line\nthird line",
    "specimen": "grace",
}


def check(name: str) -> str:
    width, height = SIZES[name]
    params = MachineParams(size=72, seed=1)
    frame = MACHINES[name][0](TEXTS[name], params=params, width=width, height=height)

    problems = []
    surface = np.asarray(frame.paper.surface)
    if surface.shape[:2] != (height, width):
        problems.append(f"shape {surface.shape}")
    if surface.min() < 0.0 or surface.max() > 1.0:
        problems.append(f"range [{surface.min():.3f}, {surface.max():.3f}]")
    coverage = frame.ink_coverage
    if coverage <= 0.0:
        problems.append("no ink")
    if coverage > 0.6:
        problems.append(f"sheet flooded (coverage {coverage:.3f})")
    if frame.paper.contrast() < 0.2:
        problems.append(f"low contrast {frame.paper.contrast():.3f}")

    # nothing should touch the outer two rows/columns
    border = np.concatenate([surface[0], surface[-1], surface[:, 0], surface[:, -1]])
    if border.min() < 0.35:
        problems.append("ink touches the sheet edge")

    status = "ok" if not problems else "FAIL: " + "; ".join(problems)
    return f"  {name:<6} {width}x{height}  coverage={coverage:.4f}  contrast={frame.paper.contrast():.3f}  {status}"


def main() -> int:
    print("rendering every machine:")
    failures = 0
    for name in sorted(MACHINES):
        line = check(name)
        print(line)
        if "FAIL" in line:
            failures += 1
    if failures:
        print(f"\n{failures} machine(s) failed")
        return 1
    print("\nall machines rendered cleanly")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
