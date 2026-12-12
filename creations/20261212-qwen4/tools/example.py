#!/usr/bin/env python3
"""example.py — use kloise as a library, not as a command.

Every frame here is built from the public API: a Font for the geometry, a Paper
for the surface, and the machines for the composition. Run it with:

    python3 tools/example.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kloise import Paper, save_surface  # noqa: E402
from kloise.machines import MachineParams, run  # noqa: E402
from kloise.press import Font, rotate_mask, stamp  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "gallery", "examples")


def example_ink_vs_strike() -> None:
    """The central distinction, in eight lines.

    ``ink`` blends toward a colour. ``strike`` multiplies. For black ink they
    coincide; for coloured ink they do not. That difference is the whole reason
    the sheet is a float surface.
    """
    sheet = Paper(200, 100, tone=0.95, fiber=0.0, seed=1)
    mask = np.zeros((100, 200), dtype=np.float32)
    mask[40:60, 30:170] = 1.0

    one_coat = sheet.copy()
    one_coat.ink(mask, density=0.8)

    two_coats = one_coat.copy()
    two_coats.strike(mask, density=0.8)

    print(f"  one coat  mean={one_coat.mean():.3f}")
    print(f"  two coats mean={two_coats.mean():.3f}  (darker: {two_coats.mean() < one_coat.mean()})")

    blue = Paper(200, 100, tone=0.95, fiber=0.0, seed=1, colour=True)
    blue.ink(mask, density=0.8, colour=(0.1, 0.2, 0.8))
    struck = blue.copy()
    struck.strike(mask, density=0.8)
    print(f"  blue ink keeps its hue: {blue.surface[..., 2].mean():.3f} blue vs "
          f"{struck.surface[..., 2].mean():.3f} after a strike")


def example_glyph_geometry() -> None:
    """Typography as measurable numbers."""
    font = Font(size=64)
    print(f"  ascent={font.ascent:.1f} descent={font.descent:.1f} "
          f"line_height={font.line_height:.1f} cap={font.cap_height:.1f}")
    for char in "AWi ":
        glyph = font.glyph(char)
        print(f"  {char!r} advance={glyph.advance:.1f} mask={glyph.mask.shape} "
              f"bearing=({glyph.bearing_x:.1f}, {glyph.bearing_y:.1f})")
    print(f"  kerning A+V = {font.kern('A', 'V'):.2f} px")
    line = font.layout("AV")
    print(f"  layout 'AV' advance={line.advance:.1f} over {len(line)} placements")


def example_transform() -> None:
    """Rotate a single glyph and print it on its own sheet."""
    font = Font(size=96)
    glyph = font.glyph("g")
    sheet = Paper(240, 240, tone=0.95, fiber=0.02, seed=2)
    turned = rotate_mask(glyph.mask, 35.0)
    mask = np.zeros((240, 240), dtype=np.float32)
    stamp(mask, turned, 60, 60)
    sheet.ink(mask, density=0.9)
    save_surface(sheet.surface, os.path.join(OUT, "example-glyph.png"))
    print(f"  rotated 'g' by 35 degrees, mass kept: {float(turned.sum()):.1f}")


def example_machine() -> None:
    """One machine, called directly."""
    frame = run(
        "water",
        "still",
        params=MachineParams(size=96, seed=3, ink=0.95, fiber=0.015),
        width=700,
        height=420,
        waterline=0.55,
        wobble=7.0,
    )
    frame.paper.save(os.path.join(OUT, "example-water.png"))
    print(f"  {frame.describe()}")


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    print("ink vs strike:")
    example_ink_vs_strike()
    print("\nglyph geometry:")
    example_glyph_geometry()
    print("\na transform:")
    example_transform()
    print("\na machine:")
    example_machine()
    print(f"\nwrote examples to {os.path.abspath(OUT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
