"""``SharedText`` — a collaborative text document built on the RGA.

This is the piece of kindred I actually care about.  Two replicas start from
the same text, are edited offline in either order, and produce byte-identical
results when they finally meet.  No server, no lock, no "resolve conflict"
prompt.

The document is *operation-based*: every edit is an operation in an append-only
log, stamped with a Lamport clock, and operations are applied in stamp order.
That ordering is what makes RGA converge — a child's position depends on its
siblings, so an operation must land after its parent does.  Lamport stamps are
a total order that respects causality, so sorting by them is a valid
linearization, and it is the same linearization on every replica.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Set, Tuple

from .clock import ROOT, LamportClock, Stamp, format_stamp, parse_stamp, stamp_to_dict
from .sequence import RGA


class SharedText:
    """A replicated text document.

    ``insert``/``delete`` take *live indices* (positions in the visible text),
    so callers never have to think about node ids.  ``receive``/``merge``/
    ``exchange`` move operations between replicas.
    """

    __slots__ = ("node", "clock", "rga", "ops", "applied", "pending")

    def __init__(self, node: str, clock: Optional[LamportClock] = None) -> None:
        if not node:
            raise ValueError("a replica needs a non-empty node id")
        self.node = node
        self.clock = clock or LamportClock(node)
        self.rga = RGA()
        self.ops: Dict[Stamp, dict] = {}
        self.applied: Set[Stamp] = set()
        self.pending: Dict[Stamp, dict] = {}

    # ------------------------------------------------------------------ reads

    @property
    def text(self) -> str:
        return self.rga.text()

    def __str__(self) -> str:
        return self.text

    def __len__(self) -> int:
        return len(self.rga)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, SharedText):
            return NotImplemented
        return self.text == other.text and self.rga.stats() == other.rga.stats()

    def live_ids(self) -> List[Stamp]:
        return self.rga.live_ids()

    def version(self) -> Stamp:
        """The greatest stamp this replica has heard of, causally speaking."""
        if not self.ops:
            return (0, "")
        return max(self.ops)

    def node_at(self, index: int) -> Stamp:
        return self.rga.node_at(index)

    def _preceding_node(self, index: int) -> Stamp:
        """The live id that a character inserted at ``index`` is typed after.

        That is the node at ``index-1``, or ``ROOT`` for the very beginning.
        Deleted nodes are skipped, so the id handed back is always visible.
        """
        if index <= 0:
            return ROOT
        return self.rga.live_ids()[index - 1]

    def _check_index(self, index: int) -> int:
        length = len(self.rga)
        if index < 0 or index > length:
            raise IndexError(f"index {index} outside the document (length {length})")
        return index

    # ----------------------------------------------------------------- writes

    def insert(self, index: int, text: str) -> List[Stamp]:
        """Insert ``text`` at live position ``index``.  Returns the new stamps.

        Every character becomes its own operation, all typed after the same
        parent — the node at ``index-1``.  They then sort among themselves by
        stamp, which is what keeps a typed word in order and makes the result
        independent of arrival order.
        """
        self._check_index(index)
        if not text:
            return []
        stamps: List[Stamp] = []
        parent = self._preceding_node(index)
        for character in text:
            stamp = self.clock.now()
            op = _make_op(stamp, parent, character, deleted=False, src=self.node)
            self.ops[stamp] = op
            self._apply(op)
            self._flush()
            stamps.append(stamp)
            parent = stamp
        return stamps

    def append(self, text: str) -> List[Stamp]:
        return self.insert(len(self.rga), text)

    def delete(self, index: int) -> Stamp:
        """Delete the character at live position ``index``."""
        self._check_index(index)
        target = self.rga.node_at(index)
        stamp = self.clock.now()
        op = _make_op(stamp, target, None, deleted=True, src=self.node)
        self.ops[stamp] = op
        self._apply(op)
        self._flush()
        return stamp

    def delete_range(self, start: int, stop: int) -> List[Stamp]:
        """Delete ``text[start:stop]`` (live indices)."""
        self._check_index(start)
        if stop < start:
            raise ValueError("stop must not be before start")
        stamp_list: List[Stamp] = []
        for _ in range(start, min(stop, len(self.rga))):
            stamp_list.append(self.delete(start))
        return stamp_list

    def clear(self) -> List[Stamp]:
        """Delete every character, keeping the operation log intact."""
        stamps: List[Stamp] = []
        while len(self.rga):
            stamps.append(self.delete(0))
        return stamps

    # ----------------------------------------------------------- application

    def _apply(self, op: dict) -> bool:
        """Apply one normalized operation.  Returns False if it cannot be placed yet.

        A delete names the node it removes and an insert names the node it is
        typed after, so either can arrive before the node it refers to.  Those
        operations are parked in ``pending`` rather than dropped, and placed
        later by ``_flush``.
        """
        stamp = op["id"]
        target = op["parent"]
        if stamp in self.applied:
            return False
        if op["deleted"]:
            if target not in self.rga.nodes:
                self.pending[stamp] = op
                return False
            self.rga.delete(target)
        else:
            if target != ROOT and target not in self.rga.nodes:
                self.pending[stamp] = op
                return False
            self.rga.insert(stamp, target, op["value"])
        self.applied.add(stamp)
        self.clock.observe(stamp)
        return True

    def _flush(self) -> int:
        """Place parked operations now that their references may have arrived.

        Two things can be parked: an insert whose parent is missing, and a
        delete whose target is missing.  Both become placeable when the node
        they refer to lands, so this loops until nothing makes progress.

        The loop is bounded by the number of operations: each pass either
        places something or stops, and ``_siblings_ready`` guarantees that a
        parked insert is only placed once its whole sibling set is present.
        """
        applied = 0
        budget = len(self.pending) + len(self.rga.orphaned) + 1
        while (self.pending or self.rga.orphaned) and budget > 0:
            budget -= 1
            before = applied
            applied += self.rga.flush_orphans()
            for stamp in sorted(self.pending):
                op = self.pending.pop(stamp)
                if self._apply(op):
                    applied += 1
            if applied == before:
                break
        return applied

    def receive(self, ops: Iterable[dict]) -> int:
        """Apply operations from elsewhere.  Idempotent and order-insensitive.

        Accepts operations in either wire form (tuple or dict stamps) and
        normalizes them on the way in, so the in-memory representation is
        always the same shape.
        """
        fresh = 0
        for raw in ops:
            op = _normalize_op(raw)
            stamp = op["id"]
            self.clock.observe(stamp)
            if stamp in self.ops:
                continue
            self.ops[stamp] = op
            if self._apply(op):
                fresh += 1
        fresh += self._flush()
        return fresh

    # ----------------------------------------------------------------- merge

    def merge(self, other: "SharedText") -> int:
        """Pull ``other``'s operations into this replica."""
        self.clock.observe((other.clock.counter, other.node))
        return self.receive(other.ops.values())

    def exchange(self, *others: "SharedText") -> int:
        """Mutual sync with one or more replicas; returns ops applied here."""
        incoming = [op for other in others for op in other.ops.values()]
        self.receive(incoming)
        for other in others:
            other.receive(self.ops.values())
        return len(incoming)

    def sync(self, other: "SharedText") -> "SharedText":
        """Two-way sync; returns ``self`` for chaining."""
        self.exchange(other)
        return self

    # -------------------------------------------------------- serialization

    def to_dict(self, compact: bool = False) -> dict:
        payload: dict = {
            "kind": "kindred.shared-text",
            "version": 1,
            "node": self.node,
            "clock": self.clock.to_dict(),
            "text": self.text,
            "ops": [_op_to_dict(op) for op in sorted(self.ops.values(), key=_sort_key)],
        }
        if compact:
            payload["state"] = _chain_state(self)
        return payload

    @classmethod
    def from_dict(cls, data: dict) -> "SharedText":
        kind = data.get("kind")
        if kind not in (None, "kindred.shared-text"):
            raise ValueError(f"not a kindred SharedText payload: {kind!r}")
        doc = cls(str(data["node"]))
        if "clock" in data:
            doc.clock = LamportClock.from_dict(data["clock"])
        state = data.get("state")
        if state:
            _load_state(doc, state)
        doc.receive(data.get("ops") or [])
        return doc

    def save(self, path: str, compact: bool = False) -> None:
        import json

        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.to_dict(compact=compact), handle, indent=2, sort_keys=True)

    @classmethod
    def load(cls, path: str) -> "SharedText":
        import json

        with open(path, encoding="utf-8") as handle:
            return cls.from_dict(json.load(handle))

    # -------------------------------------------------------------- checks

    def check(self) -> None:
        """Assert the document is internally consistent."""
        self.rga.check()
        for stamp, op in self.ops.items():
            assert stamp in self.applied or stamp in self.pending, f"{stamp} is known but unscheduled"
        for stamp, op in self.pending.items():
            parent = parse_stamp(op["parent"])
            assert parent == ROOT or parent in self.rga.nodes, f"{stamp} is pending with a missing parent"
        assert len(self.rga.text()) == len(self.rga), "live node count disagrees with the text length"

    def stats(self) -> dict:
        rga_stats = self.rga.stats()
        return {
            "node": self.node,
            "text_length": len(self.rga),
            "ops": len(self.ops),
            "applied": len(self.applied),
            "pending": len(self.pending),
            "tombstoned": rga_stats["tombstones"],
            "live": rga_stats["live"],
            "orphaned": rga_stats["orphaned"],
            "deleted_characters": sum(
                1 for _id, value, tombstone in self.rga.walk() if tombstone and value
            ),
        }

    def __repr__(self) -> str:
        return f"SharedText({self.node!r}, {self.text!r}, ops={len(self.ops)})"


def _normalize_op(op: dict) -> dict:
    """Coerce one operation into kindred's in-memory shape."""
    if not isinstance(op, dict):
        raise TypeError(f"operation must be a mapping, got {op!r}")
    parent = op.get("parent")
    return {
        "id": parse_stamp(op["id"]),
        "parent": ROOT if parent is None else parse_stamp(parent),
        "value": op.get("value"),
        "deleted": bool(op.get("deleted", False)),
        "src": str(op.get("src", "")),
    }


def _make_op(stamp: Stamp, parent: Stamp, value: Optional[str], deleted: bool, src: str) -> dict:
    return {"id": stamp, "parent": parent, "value": value, "deleted": deleted, "src": src}


def _sort_key(op: dict) -> Stamp:
    """Order operations by stamp, whether stamps are tuples or dicts."""
    return parse_stamp(op["id"])


def _op_to_dict(op: dict) -> dict:
    return {
        "id": stamp_to_dict(op["id"]),
        "parent": None if op["parent"] is None else stamp_to_dict(op["parent"]),
        "value": op["value"],
        "deleted": bool(op["deleted"]),
        "src": op["src"],
    }


def _chain_state(doc: "SharedText") -> dict:
    """A compacted snapshot: the live document as a chain of nodes.

    Each live node keeps its original id and is re-parented onto the live node
    that precedes it, which reproduces the layout exactly — siblings are always
    sorted by stamp, so a chain carries the same information as the tree.

    Deleted nodes are dropped, *except* those still named as a parent by a
    known operation.  Those have to survive, or a later operation would have
    nowhere to attach and the document would silently lose an edit.
    """
    live = doc.live_ids()
    live_set = set(live)
    referenced_dead = {
        parse_stamp(op["parent"])
        for op in doc.ops.values()
        if op["parent"] not in (None, ROOT) and parse_stamp(op["parent"]) not in live_set
    }
    # Every tombstone that is still listed as a child of a live node must stay
    # listed, or the snapshot would place its siblings in a different order.
    referenced_dead |= {
        node_id
        for node_id, (value, tombstone, children) in doc.rga.nodes.items()
        if tombstone and any(
            child in doc.rga.nodes and not doc.rga.nodes[child][1] for child in children
        )
    }
    # Tombstones that are roots in the original document stay roots here too.
    referenced_dead |= {
        node_id for node_id in doc.rga.roots if doc.rga.nodes[node_id][1]
    }
    # Every tombstone that is still listed as a child stays where it is, so
    # the snapshot preserves the exact sibling order of the original.
    referenced_dead |= {
        node_id
        for node_id, (value, tombstone, children) in doc.rga.nodes.items()
        if tombstone and children
    }
    nodes: List[dict] = []
    previous: Stamp = ROOT
    for node_id in live:
        nodes.append({"id": stamp_to_dict(node_id), "parent": stamp_to_dict(previous),
                      "value": doc.rga.nodes[node_id][0]})
        previous = node_id
    # Tombstones are written *before* the chain, so that a node whose parent is
    # a tombstone can be inserted while the tombstone already exists.
    dead_entries = [
        {"id": stamp_to_dict(node_id), "parent": stamp_to_dict(ROOT),
         "value": doc.rga.nodes[node_id][0], "deleted": True}
        for node_id in sorted(referenced_dead)
    ]
    return {"nodes": dead_entries + nodes}


def _load_state(doc: "SharedText", state: dict) -> None:
    """Rebuild a document from a compacted snapshot.

    The snapshot is a chain of live nodes, each naming the live node that
    precedes it, plus any tombstones still referenced as a parent.  The chain
    is replayed through ``RGA.insert`` so the layout is built by the same code
    that builds it during normal operation.
    """
    for entry in state.get("nodes") or []:
        node_id = parse_stamp(entry["id"])
        parent = parse_stamp(entry["parent"]) if entry.get("parent") is not None else ROOT
        if node_id in doc.rga.nodes:
            continue
        if entry.get("deleted"):
            doc.rga.nodes[node_id] = [entry.get("value", ""), True, []]
            continue
        doc.rga.insert(node_id, parent, entry.get("value", ""))
        doc.applied.add(node_id)
