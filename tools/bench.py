#!/usr/bin/env python3
"""A small benchmark for kindred.

Measures what actually matters for a CRDT: how long an edit takes, how long a
merge takes, and how the document behaves as it grows.  Run it with
`python tools/bench.py`.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kindred import SharedText  # noqa: E402


def time_it(label: str, function, repeats: int = 1) -> float:
    start = time.perf_counter()
    for _ in range(repeats):
        function()
    elapsed = (time.perf_counter() - start) / repeats
    print(f"{label:<34} {elapsed * 1000:9.3f} ms")
    return elapsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--characters", type=int, default=2000)
    parser.add_argument("--rounds", type=int, default=200)
    args = parser.parse_args()

    print(f"kindred benchmark: {args.characters} characters, {args.rounds} rounds\n")

    doc = SharedText("bench")
    time_it("type 1000 characters", lambda: doc.insert(0, "x" * 1000))
    print(f"  document now holds {len(doc)} characters\n")

    peer = SharedText("peer")
    peer.insert(0, doc.text)
    time_it("merge a full replica", lambda: doc.exchange(peer))

    rng = random.Random(0)
    start = time.perf_counter()
    for _ in range(args.rounds):
        doc.insert(rng.randint(0, len(doc)), "q")
        doc.delete(rng.randint(0, len(doc) - 1))
    elapsed = time.perf_counter() - start
    print(f"{'mixed edit + delete':<34} {elapsed / args.rounds * 1000:9.3f} ms per round")
    print(f"  {args.rounds} rounds, document holds {len(doc)} characters\n")

    big = SharedText("big")
    time_it(f"type {args.characters} characters", lambda: big.insert(0, "y" * args.characters))
    other = SharedText("other")
    other.insert(0, big.text)
    time_it("exchange with a full replica", lambda: big.exchange(other))
    snapshot = SharedText.from_dict(big.to_dict(compact=True))
    time_it("restore from a compact snapshot", lambda: SharedText.from_dict(big.to_dict(compact=True)))
    assert snapshot.text == big.text
    print(f"\nsnapshot agrees: {snapshot.text == big.text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
