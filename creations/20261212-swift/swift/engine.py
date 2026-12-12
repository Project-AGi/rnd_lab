"""Headless driver for the swift engine.

Steps a Flock and yields frames. Runs with no browser: use it to export
frames to JSON for inspection, or as the loop the web server feeds.

    python3 -m swift.engine --frames 5 --seed 1
"""

from __future__ import annotations

import argparse
import json
from typing import Dict, Iterator, Optional

from .core import Flock, Params, Vec2


def make_flock(seed: int = 0, **overrides) -> Flock:
    params = Params(**overrides) if overrides else Params()
    return Flock(params, seed=seed)


def run(flock: Flock, frames: int) -> Iterator[Dict]:
    """Yield one frame dict per step.

    A frame is JSON-serialisable: the list of bird positions plus the
    predator position, in world coordinates.
    """
    out = []
    for _ in range(frames):
        flock.step()
        out.append({
            "birds": [list(map(round, p)) for p in flock.snapshot()],
            "predator": (list(map(round, flock.predator.as_tuple()))
                         if flock.predator else None),
        })
    return out


def _cli() -> None:
    ap = argparse.ArgumentParser(description="Run the swift engine headless.")
    ap.add_argument("--frames", type=int, default=5, help="frames to emit")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--count", type=int, default=220)
    ap.add_argument("--out", type=str, default=None, help="write JSON here")
    args = ap.parse_args()

    flock = make_flock(seed=args.seed, count=args.count)
    frames = list(run(flock, args.frames))
    payload = {"seed": args.seed, "count": args.count, "frames": frames}
    text = json.dumps(payload)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
        print(f"wrote {args.out} ({len(frames)} frames)")
    else:
        print(text)


if __name__ == "__main__":
    _cli()
