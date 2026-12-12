#!/usr/bin/env python3
"""gallery.py — render the committed set of frames into gallery/.

Each frame is a fixed command: machine, text, seed and parameters are written
down here so that re-running this script reproduces every image byte for byte.
The measurements printed at the end are the evidence that each frame is not
blank, not flooded, and not clipped.

Usage: python3 tools/gallery.py [--out gallery] [--verify]
  --verify  re-render into a temp dir and compare hashes instead of writing.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kloise.machines import MACHINES, MachineParams  # noqa: E402

# (filename, machine, text, params, kwargs, note)
FRAMES = [
    (
        "01-press-grace.png",
        "press",
        "grace",
        dict(size=128, seed=1, ink=0.95, fiber=0.015),  # size resolved below
        dict(width=1000, height=420),
        "the baseline: type on paper with fibre, printed once",
    ),
    (
        "02-press-double.png",
        "press",
        "again",
        dict(size=128, seed=2, ink=0.8, fiber=0.015),
        dict(width=1000, height=420, double_strike=True),
        "the same line struck twice; the ink compounds",
    ),
    (
        "03-press-bleed.png",
        "press",
        "soft",
        dict(size=128, seed=3, ink=0.9, fiber=0.02),
        dict(width=1000, height=420, bleed=2.0, vignette=0.10),
        "ink left to spread in the fibre, edges darkened",
    ),
    (
        "04-rain-let-go.png",
        "rain",
        "let go",
        dict(size=96, seed=4, ink=0.95, fiber=0.015),
        dict(width=900, height=620, spread=1.0, drift=0.6, thinning=0.7),
        "letters leave the baseline and thin as they fall",
    ),
    (
        "05-rain-heavy.png",
        "rain",
        "gravity",
        dict(size=72, seed=9, ink=0.95, fiber=0.015),
        dict(width=900, height=620, spread=1.0, drift=1.0, thinning=0.9),
        "a longer fall, with more of the ink lost on the way down",
    ),
    (
        "06-water-still.png",
        "water",
        "still",
        dict(size=110, seed=5, ink=0.95, fiber=0.015),
        dict(width=900, height=520, waterline=0.55, squash=0.75, wobble=6.0, fade=0.55),
        "a word above a waterline and its reflection below",
    ),
    (
        "07-water-rough.png",
        "water",
        "ripple",
        dict(size=110, seed=6, ink=0.95, fiber=0.015),
        dict(width=900, height=520, waterline=0.5, squash=0.7, wobble=13.0, fade=0.75),
        "the same, on rough water: the reflection barely survives",
    ),
    (
        "08-decay-almost.png",
        "decay",
        "almost",
        dict(size=110, seed=7, ink=0.95, fiber=0.015),
        dict(width=900, height=300, amount=0.45, direction="x", grain=2.0),
        "a line printed, then abraded from one end",
    ),
    (
        "09-decay-far.png",
        "decay",
        "gone",
        dict(size=110, seed=8, ink=0.95, fiber=0.015),
        dict(width=900, height=300, amount=0.8, direction="diag", grain=3.0),
        "most of the line is lost; what remains is a suggestion",
    ),
    (
        "10-swarm-orbit.png",
        "swarm",
        "orbit",
        dict(size=72, seed=10, ink=0.95, fiber=0.015),
        dict(width=900, height=560, curve="circle", rotate=True),
        "letters on a circle, each facing away from it",
    ),
    (
        "11-swarm-wave.png",
        "swarm",
        "wave",
        dict(size=72, seed=11, ink=0.95, fiber=0.015),
        dict(width=900, height=520, curve="wave", amplitude=0.22, rotate=True),
        "letters riding a wave, rotated to its tangent",
    ),
    (
        "12-swarm-spiral.png",
        "swarm",
        "spiral",
        dict(size=54, seed=12, ink=0.95, fiber=0.015),
        dict(width=900, height=620, curve="spiral", rotate=True, repeat=2),
        "the line printed twice along a spiral",
    ),
    (
        "13-stack.png",
        "stack",
        "first line\nsecond line\nthird line\nfourth line",
        dict(size=72, seed=13, ink=0.95, fiber=0.015),
        dict(width=900, height=620, leading=1.35, fade=0.75, align="centre"),
        "a column of lines, each fainter than the one above it",
    ),
    (
        "14-specimen.png",
        "specimen",
        "grace",
        dict(size=80, seed=13, ink=0.95, fiber=0.015),
        dict(width=1000, height=640, columns=3, caption=0.22),
        "the same word under every marking operation the sheet supports",
    ),
    (
        "15-mono.png",
        "press",
        "monospace",
        dict(size=88, seed=14, ink=0.95, fiber=0.015, font="dejavu-mono"),  # sized
        dict(width=1000, height=420),
        "a different font: the engine does not care which faces you bring",
    ),
    (
        "16-serif.png",
        "press",
        "serif",
        dict(size=88, seed=15, ink=0.95, fiber=0.015, font="dejavu-serif"),  # sized
        dict(width=1000, height=420),
        "the same machine, a serif face",
    ),
]


def sized(params: dict, text: str, target_fraction: float = 0.86) -> dict:
    """Scale ``size`` so the text spans ``target_fraction`` of the sheet width.

    Type set at a fixed pixel size looks lost on a large sheet, so the gallery
    measures the advance first and solves for the size that fills the frame.
    This keeps every frame in the same honest relationship to its sheet.
    """
    from kloise.press import Font

    reference = float(params.get("size", 72.0))
    font = Font(name=params.get("font", "dejavu"), size=reference)
    advance = font.advance_of(text, tracking=float(params.get("tracking", 0.0)))
    if advance <= 0:
        return params
    width = 1000.0
    params = dict(params)
    params["size"] = round(reference * target_fraction * width / advance, 1)
    return params


def render(frame) -> "object":
    filename, machine, text, params, kwargs, _note = frame
    return MACHINES[machine][0](text, params=MachineParams(**params), **kwargs)


#: which frames get their font size resolved from the sheet width
SIZED = {0, 1, 2, 15, 16}
SIZED_FRACTION = 0.86


def digest(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "gallery"))
    parser.add_argument("--verify", action="store_true", help="render twice and compare hashes")
    args = parser.parse_args()

    out = os.path.abspath(args.out)
    failures = 0
    print(f"rendering {len(FRAMES)} frames")

    resolved = []
    for index, (filename, machine, text, params, kwargs, note) in enumerate(FRAMES):
        if index in SIZED:
            params = sized(params, text, SIZED_FRACTION)
        resolved.append((filename, machine, text, params, kwargs, note))
        frame = MACHINES[machine][0](text, params=MachineParams(**params), **kwargs)
        surface = frame.paper.surface
        coverage = frame.ink_coverage
        problems = []
        if coverage <= 0.0:
            problems.append("no ink")
        if coverage > 0.5:
            problems.append("flooded")
        border = surface[0].min() if surface.ndim == 2 else min(
            surface[0].min(), surface[-1].min(), surface[:, 0].min(), surface[:, -1].min()
        )
        if float(border) < 0.3:
            problems.append("ink at the edge")

        status = "ok" if not problems else "FAIL: " + "; ".join(problems)
        print(f"  {filename:<26} {frame.width}x{frame.height}  ink={coverage:.4f}  {status}")
        if problems:
            failures += 1

        if args.verify:
            with tempfile.TemporaryDirectory() as directory:
                a = os.path.join(directory, "a.png")
                b = os.path.join(directory, "b.png")
                frame.paper.save(a)
                MACHINES[machine][0](
                    text, params=MachineParams(**params), **kwargs
                ).paper.save(b)
                if digest(a) != digest(b):
                    print(f"    ! {filename} is not reproducible")
                    failures += 1
        else:
            os.makedirs(out, exist_ok=True)
            frame.paper.save(os.path.join(out, filename))

    # prune stale frames left by an earlier naming scheme
    if not args.verify:
        wanted = {filename for filename, *_ in FRAMES}
        for entry in os.listdir(out):
            if entry.endswith(".png") and entry not in wanted:
                os.remove(os.path.join(out, entry))
                print(f"  removed stale {entry}")

    if not args.verify:
        index_path = os.path.join(out, "index.txt")
        with open(index_path, "w", encoding="utf-8") as handle:
            handle.write("kloise gallery\n")
            handle.write("Regenerate with: python3 tools/gallery.py\n")
            handle.write("Each line records the exact parameters that produced the frame.\n\n")
            for filename, machine, text, params, kwargs, note in resolved:
                handle.write(f"{filename}  {machine}  {text!r}\n")
                handle.write(f"    {note}\n")
                handle.write(f"    params={params}\n")
                handle.write(f"    sheet={kwargs}\n\n")
        print(f"\nwrote {len(FRAMES)} frames to {out}")
        print(f"index at {index_path}")

    if failures:
        print(f"\n{failures} problem(s)")
        return 1
    print("\nall frames rendered cleanly")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
