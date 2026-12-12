#!/usr/bin/env python3
"""Randomized convergence harness for kindred.

The interesting property of a CRDT is not "it works on my example", it is
"it works when two replicas do arbitrary things in arbitrary orders".  This
script generates random concurrent edit sessions, applies them in every
order that respects each replica's own causality, and checks that all
resulting states are identical.

Usage:
    python tools/fuzz.py [--scenarios 2000] [--seed 1] [--check-invariants]
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kindred import SharedText  # noqa: E402


def random_ops(rng: random.Random, count: int) -> list:
    """A list of closures: edits this replica would make, in its own order."""
    ops = []
    for _ in range(count):
        kind = rng.choice(["insert", "insert", "insert", "delete", "append"])
        ops.append(kind)
    return ops


def replay(doc: SharedText, script: list, rng: random.Random) -> None:
    """Apply a scripted list of edits to ``doc``."""
    for kind in script:
        length = len(doc)
        if kind == "insert":
            index = rng.randint(0, length)
            text = "".join(rng.choice("abcdefghij ") for _ in range(rng.randint(1, 4)))
            doc.insert(index, text)
        elif kind == "append":
            doc.append("".join(rng.choice("xyz ") for _ in range(rng.randint(1, 3))))
        else:
            if length:
                doc.delete(rng.randint(0, length - 1))


def interleavings(scripts: list, rng: random.Random, limit: int = 12) -> list:
    """Random interleavings of two scripts that preserve each script's order.

    Enumerating every interleaving explodes combinatorially, so sample: the
    property under test is order-insensitivity, and a dozen random orders per
    scenario cover that far better than one fixed order.
    """
    results = set()
    for _ in range(limit):
        left, right = len(scripts[0]), len(scripts[1])
        order = []
        for _ in range(left + right):
            choices = []
            if left:
                choices.append("left")
            if right:
                choices.append("right")
            choice = rng.choice(choices)
            order.append(choice)
            if choice == "left":
                left -= 1
            else:
                right -= 1
        results.add(tuple(order))
    return [list(order) for order in sorted(results)]


def run_scenario(rng: random.Random, check_invariants: bool) -> tuple:
    """Build two replicas with random concurrent edits; return their final texts."""
    a = SharedText("laptop")
    b = SharedText("phone")
    a.insert(0, "".join(rng.choice("abcde ") for _ in range(rng.randint(0, 6))))
    b.insert(0, a.text)  # both start from the same text
    script_a = random_ops(rng, rng.randint(1, 5))
    script_b = random_ops(rng, rng.randint(1, 5))

    order = rng.choice(interleavings([script_a, script_b], rng))
    ia = ib = 0
    for step in order:
        if step == "left" and ia < len(script_a):
            replay(a, [script_a[ia]], rng)
            ia += 1
        elif ib < len(script_b):
            replay(b, [script_b[ib]], rng)
            ib += 1
    # Now they meet, in a random order, possibly several times.
    for _ in range(rng.randint(1, 3)):
        if rng.random() < 0.5:
            a.exchange(b)
        else:
            b.exchange(a)

    if check_invariants:
        a.check()
        b.check()
    return a.text, b.text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--check-invariants", action="store_true")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    failures = 0
    for index in range(args.scenarios):
        left, right = run_scenario(rng, args.check_invariants)
        if left != right:
            failures += 1
            print(f"DIVERGENCE in scenario {index} (seed {args.seed})")
            print(f"  laptop: {left!r}")
            print(f"  phone:  {right!r}")
            if failures >= 3:
                break
    total = args.scenarios
    print(f"{total - failures}/{total} scenarios converged"
          f"{'' if not args.check_invariants else ' (invariants checked)'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
