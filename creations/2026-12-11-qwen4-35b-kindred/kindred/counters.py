"""State-based counters.

A counter is the easiest CRDT there is, and the most useful: it merges by
taking a maximum per replica, so it needs no ordering, no lock and no server.
"""

from __future__ import annotations

from typing import Dict, Iterable, Mapping

from typing import Any

from .clock import format_stamp, parse_stamp


class GCounter:
    """A grow-only counter: ``merge`` takes the max of each replica's count.

    ``increment`` only ever moves the local replica's value, so a GCounter
    never goes down.  Use a PNCounter if you need decrements.
    """

    __slots__ = ("counts",)

    def __init__(self, counts: Mapping[str, int] | None = None) -> None:
        self.counts: Dict[str, int] = {str(k): int(v) for k, v in (counts or {}).items()}

    def increment(self, node: str, amount: int = 1) -> None:
        if amount < 0:
            raise ValueError("a GCounter cannot go down; use PNCounter")
        self.counts[node] = self.counts.get(node, 0) + amount

    def value(self) -> int:
        return sum(self.counts.values())

    def merge(self, other: "GCounter") -> "GCounter":
        merged = GCounter(self.counts)
        for node, count in other.counts.items():
            merged.counts[node] = max(merged.counts.get(node, 0), count)
        return merged

    def __add__(self, other: "GCounter") -> GCounter:  # convenience
        return self.merge(other)

    def to_dict(self) -> dict:
        return {"type": "gcounter", "counts": dict(self.counts)}

    @classmethod
    def from_dict(cls, data: Mapping) -> "GCounter":
        return cls(data.get("counts", {}))

    def __repr__(self) -> str:
        return f"GCounter({self.counts!r})"


class PNCounter:
    """A positive/negative counter: one GCounter for ``+``, one for ``-``.

    ``value()`` is ``adds - gets``.  Note that this is intentionally not
    clamped at zero: if two replicas each independently add and remove, the
    honest answer is the sum, not a guess.
    """

    __slots__ = ("adds", "gets")

    def __init__(self, adds: Mapping[str, int] | None = None,
                 gets: Mapping[str, int] | None = None) -> None:
        self.adds = GCounter(adds)
        self.gets = GCounter(gets)

    def increment(self, node: str, amount: int = 1) -> None:
        self.adds.increment(node, amount)

    def decrement(self, node: str, amount: int = 1) -> None:
        self.gets.increment(node, amount)

    def value(self) -> int:
        return self.adds.value() - self.gets.value()

    def merge(self, other: "PNCounter") -> "PNCounter":
        return PNCounter(
            self.adds.merge(other.adds).counts,
            self.gets.merge(other.gets).counts,
        )

    def to_dict(self) -> dict:
        return {"type": "pncounter", "adds": dict(self.adds.counts), "gets": dict(self.gets.counts)}

    @classmethod
    def from_dict(cls, data: Mapping) -> "PNCounter":
        return cls(data.get("adds", {}), data.get("gets", {}))

    def __repr__(self) -> str:
        return f"PNCounter({self.value()})"


class LWWRegister:
    """A last-writer-wins register.

    The tie-break matters more than the "last writer" part.  When two replicas
    write the same timestamp — which happens constantly when the clocks are
    Lamport rather than wall clocks — the value with the greater ``repr``
    wins.  That is arbitrary but *identical on every replica*, which is the
    property that actually matters.
    """

    __slots__ = ("stamp", "value")

    def __init__(self, value: Any = None, stamp=None) -> None:
        self.value = value
        self.stamp = stamp

    def set(self, value: Any, stamp) -> None:
        other = parse_stamp(stamp)
        if self.stamp is None or self.stamp < other:
            self.stamp, self.value = other, value

    def merge(self, other: "LWWRegister") -> "LWWRegister":
        if self.stamp is None and other.stamp is None:
            return LWWRegister(self.value, None)
        if self.stamp is None:
            return LWWRegister(other.value, other.stamp)
        if other.stamp is None:
            return LWWRegister(self.value, self.stamp)
        if other.stamp > self.stamp:
            return LWWRegister(other.value, other.stamp)
        if other.stamp == self.stamp:
            # Same stamp: pick the larger value so every replica picks the same one.
            if repr(other.value) > repr(self.value):
                return LWWRegister(other.value, other.stamp)
            return LWWRegister(self.value, self.stamp)
        return LWWRegister(self.value, self.stamp)

    def to_dict(self) -> dict:
        return {
            "type": "lwwregister",
            "value": self.value,
            "stamp": None if self.stamp is None else {"c": self.stamp[0], "n": self.stamp[1]},
        }

    @classmethod
    def from_dict(cls, data: Mapping) -> "LWWRegister":
        stamp = data.get("stamp")
        return cls(data.get("value"), None if stamp is None else parse_stamp(stamp))

    def __repr__(self) -> str:
        return f"LWWRegister({self.value!r}, stamp={self.stamp})"


class ORSet:
    """An observed-remove set.

    Every element is added under a unique *tag* (a stamp), and removing an
    element removes the tags it has actually observed.  That is the whole
    point: an add that happened concurrently with a remove survives it,
    because the remover never saw the tag.  A naive "add to a set, remove
    from a set" CRDT loses exactly those concurrent edits and silently
    corrupts the document.
    """

    __slots__ = ("entries", "tombstones")

    def __init__(self) -> None:
        self.entries: Dict[Any, set] = {}     # element -> live tags
        self.tombstones: set = set()          # (element, tag) pairs removed

    def add(self, element: Any, tag) -> None:
        self.entries.setdefault(element, set()).add(parse_stamp(tag))

    def remove(self, element: Any) -> set:
        """Remove observed occurrences; returns the tags that were removed."""
        tags = set(self.entries.pop(element, set()))
        for tag in tags:
            self.tombstones.add((element, tag))
        return tags

    def discard(self, element: Any) -> set:
        return self.remove(element)

    def __contains__(self, element: Any) -> bool:
        return bool(self.entries.get(element))

    def __iter__(self):
        return iter(self.entries)

    def __len__(self) -> int:
        return len(self.entries)

    def merge(self, other: "ORSet") -> "ORSet":
        merged = ORSet()
        merged.tombstones = set(self.tombstones) | set(other.tombstones)
        for source in (self, other):
            for element, tags in source.entries.items():
                live = set(tags)
                for tag in tags:
                    if (element, tag) in merged.tombstones:
                        live.discard(tag)
                if live:
                    merged.entries.setdefault(element, set()).update(live)
        return merged

    def to_dict(self) -> dict:
        return {
            "type": "orset",
            "entries": {repr(k): sorted(format_stamp(t) for t in v) for k, v in self.entries.items()},
            "tombstones": sorted({(e, format_stamp(t)) for e, t in self.tombstones}),
        }

    @classmethod
    def from_dict(cls, data: Mapping) -> "ORSet":
        out = ORSet()
        for key, tags in (data.get("entries") or {}).items():
            out.entries[key] = {parse_stamp(t) for t in tags}
        for item in data.get("tombstones") or []:
            element, tag = item
            out.tombstones.add((element, parse_stamp(tag)))
        return out

    def __repr__(self) -> str:
        return f"ORSet({sorted(map(repr, self.entries))})"

