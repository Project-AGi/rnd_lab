"""Lamport clocks and causal stamps.

A *stamp* identifies one operation forever.  It is a pair ``(counter, node)``
where ``counter`` comes from a Lamport clock and ``node`` is the id of the
replica that generated it.  Two stamps are comparable, which is what lets
kindred put every operation in a single deterministic order.

Why a pair and not just an integer: counters alone tie when two replicas
happen to pick the same number.  The node id breaks the tie without any
coordination, so the ordering is total and reproducible on every replica.
"""

from __future__ import annotations

from typing import Any, Iterable, Tuple

Stamp = Tuple[int, str]

#: The virtual node every document starts from.  Inserting at the very
#: beginning of a document means "insert after the root", not "insert at 0".
ROOT: Stamp = (0, "")


def format_stamp(stamp: Stamp) -> str:
    counter, node = stamp
    return f"{counter}:{node or 'root'}"


def parse_stamp(value: Any) -> Stamp:
    """Accept ``(counter, node)``, ``"12:alice"`` or ``{"c":12,"n":"alice"}``."""
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return (int(value[0]), str(value[1]))
    if isinstance(value, dict):
        return (int(value["c"]), str(value.get("n", "")))
    if isinstance(value, str):
        text = value.strip()
        if text in ("", "root"):
            return ROOT
        counter, _, node = text.partition(":")
        node = node.strip()
        return (int(counter), "" if node == "root" else node)
    raise TypeError(f"cannot read a stamp from {value!r}")


def stamp_to_dict(stamp: Stamp) -> dict:
    counter, node = stamp
    return {"c": counter, "n": node}


class LamportClock:
    """A Lamport clock bound to one replica id.

    ``now()`` hands out the next stamp.  ``observe()`` absorbs a stamp seen
    from another replica, which is what keeps the clocks from drifting apart
    while the replicas are offline.
    """

    __slots__ = ("node", "counter")

    def __init__(self, node: str, counter: int = 0) -> None:
        if not node:
            raise ValueError("a clock needs a non-empty node id")
        self.node = node
        self.counter = counter

    @property
    def stamp(self) -> Stamp:
        return (self.counter, self.node)

    def now(self) -> Stamp:
        """Take the next stamp and advance."""
        self.counter += 1
        return self.stamp

    def tick(self, times: int = 1) -> None:
        """Advance without generating an operation (used when reading)."""
        self.counter += times

    def observe(self, stamp: Stamp) -> None:
        """Merge in a stamp from elsewhere; never move backwards."""
        counter, _node = stamp
        if counter > self.counter:
            self.counter = counter

    def observe_all(self, stamps: Iterable[Stamp]) -> None:
        for stamp in stamps:
            self.observe(stamp)

    def to_dict(self) -> dict:
        return {"node": self.node, "counter": self.counter}

    @classmethod
    def from_dict(cls, data: dict) -> "LamportClock":
        return cls(str(data["node"]), int(data.get("counter", 0)))

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"LamportClock({self.node!r}, {self.counter})"
