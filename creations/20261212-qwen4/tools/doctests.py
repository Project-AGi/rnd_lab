#!/usr/bin/env python3
"""doctests.py — run the examples hidden in the docstrings.

The library's docstrings contain working examples. This runs them so they
cannot rot into lies.
"""
from __future__ import annotations

import doctest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import kloise.machines  # noqa: E402
import kloise.paper  # noqa: E402
import kloise.press  # noqa: E402

MODULES = [kloise.paper, kloise.press, kloise.machines]


def main() -> int:
    total_failed = 0
    total_attempted = 0
    for module in MODULES:
        result = doctest.testmod(module, verbose=False)
        total_failed += result.failed
        total_attempted += result.attempted
        print(f"  {module.__name__:<20} {result.attempted} examples, {result.failed} failed")
    if total_failed:
        print(f"\n{total_failed} doctest failure(s)")
        return 1
    print(f"\nall {total_attempted} docstring examples pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
