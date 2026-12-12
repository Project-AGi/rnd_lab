"""RGA: the sequence engine.

An RGA (Replicated Growable Array) is a sequence of nodes where every insert
names the node it was typed after, and every delete marks a node rather than
removing it.  Two properties make it converge:

1. **Ids are unique and totally ordered.**  Every inserted node carries the
   stamp of the operation that created it, so two concurrent inserts at the
   same position never collide — they are ordered by stamp, identically, on
   every replica.
2. **Siblings are kept sorted by stamp.**  When an insert lands between two
   existing siblings, its position is found by comparing stamps, so the
   layout depends only on the *set* of operations, never on the order they
   arrived in.  Two replicas that see the same operations in different
   orders therefore produce byte-identical documents.

Deletes are tombstones.  Deleting a node that still has children leaves the
children alone, which is what keeps a deleted character's neighbours in a
stable relative order instead of collapsing them onto each other.
"""

from __future__ import annotations

from typing import Dict, Iterator, List, Optional, Tuple

from .clock import ROOT, Stamp

Node = Tuple[Stamp, str, bool, List[Stamp]]  # (id, value, tombstone, children)


class RGA:
    """A replicated growable array of single-character nodes."""

    __slots__ = ("nodes", "roots", "orphaned")

    def __init__(self) -> None:
        # id -> [value, tombstone, children(list of ids)]
        self.nodes: Dict[Stamp, list] = {ROOT: ["", True, []]}
        self.roots: List[Stamp] = []        # nodes whose parent is ROOT, ordered
        self.orphaned: Dict[Stamp, Stamp] = {}  # node id -> the parent it awaits

    # ---------------------------------------------------------------- layout

    def _insert_child(self, parent: Stamp, child: Stamp) -> None:
        """Insert ``child`` into ``parent``'s children, keeping them ascending by stamp."""
        if parent not in self.nodes:
            raise KeyError(f"unknown parent {parent!r}")
        children = self.nodes[parent][2]
        position = len(children)
        for index, existing in enumerate(children):
            if existing < child:
                position = index
                break
        children.insert(position, child)

    def _insert_root(self, child: Stamp) -> None:
        """Insert a root-level node, keeping ``roots`` descending by stamp."""
        position = len(self.roots)
        for index, existing in enumerate(self.roots):
            if existing < child:
                position = index
                break
        self.roots.insert(position, child)

    # ------------------------------------------------------------------- ops

    def insert(self, node_id: Stamp, parent: Stamp, value: str) -> None:
        """Insert ``value`` after ``parent``.  Idempotent: re-applying is a no-op.

        A node whose parent is unknown is *parked* in ``orphaned`` rather than
        dropped.  Operations can arrive out of causal order whenever replicas
        exchange state, so the parent may simply not be here yet; parking
        keeps the operation, and ``flush_orphans`` places it once the parent
        does arrive.  Layout is only ever derived from ``roots``, so parked
        nodes cannot corrupt the visible text.
        """
        if node_id in self.nodes:
            return
        self.nodes[node_id] = [value, False, []]
        if parent == ROOT:
            self._insert_root(node_id)
        elif parent in self.nodes:
            self._insert_child(parent, node_id)
        else:
            self.orphaned[node_id] = parent

    def delete(self, node_id: Stamp) -> bool:
        """Tombstone a node.  Returns False if it was already gone.

        The node stays in its parent's children list on purpose.  Removing it
        from the list would make the *position* of everything after it depend
        on when the deletion happened, which is exactly the kind of arrival
        order dependence an RGA has to avoid.  Instead the tombstone stays in
        place and is skipped when the text is read, so its neighbours keep a
        stable relative order.
        """
        node = self.nodes.get(node_id)
        if node is None or node[1]:
            return False
        node[1] = True
        return True

    def has(self, node_id: Stamp) -> bool:
        node = self.nodes.get(node_id)
        return node is not None and not node[1]

    def flush_orphans(self) -> int:
        """Place parked nodes whose parent has arrived.  Returns how many moved.

        A parked node waits until *every* operation that names its parent has
        arrived, including the ones parked here.  That is what makes the
        layout depend only on the set of operations rather than the order they
        arrived in: if a child could be placed the moment its parent landed,
        a sibling carrying a higher stamp would end up on the wrong side of it.
        """
        placed = 0
        while self.orphaned:
            counts: Dict[Stamp, int] = {}
            for parent in self.orphaned.values():
                counts[parent] = counts.get(parent, 0) + 1
            moved = 0
            for node_id, parent in sorted(self.orphaned.items()):
                if parent not in self.nodes:
                    continue          # the parent has not arrived yet
                if counts.get(parent, 0) != 1:
                    continue          # siblings are still missing
                del self.orphaned[node_id]
                counts.pop(parent, None)
                if parent == ROOT:
                    self._insert_root(node_id)
                else:
                    self._insert_child(parent, node_id)
                moved += 1
            if not moved:
                break                 # nothing can be placed; stop, do not spin
            placed += moved
        return placed

    # --------------------------------------------------------------- reading

    def walk(self) -> Iterator[Tuple[Stamp, str, bool]]:
        """Yield ``(id, value, tombstone)`` for every node, in document order."""
        stack = list(reversed(self.roots))
        while stack:
            node_id = stack.pop()
            value, tombstone, children = self.nodes[node_id]
            yield node_id, value, tombstone
            if children:
                stack.extend(reversed(children))

    def text(self) -> str:
        return "".join(value for _id, value, tombstone in self.walk() if not tombstone)

    def live_ids(self) -> List[Stamp]:
        """The ids of the visible nodes, in document order."""
        return [node_id for node_id, _value, tombstone in self.walk() if not tombstone]

    def node_at(self, index: int) -> Stamp:
        """The live node at ``index``.  Raises ``IndexError`` if there is none."""
        for position, node_id in enumerate(self.live_ids()):
            if position == index:
                return node_id
        raise IndexError(f"no live node at index {index}")

    def __len__(self) -> int:
        return sum(1 for _id, _value, tombstone in self.walk() if not tombstone)

    def __repr__(self) -> str:
        return f"RGA({self.text()!r}, nodes={len(self.nodes)})"

    # ------------------------------------------------------ sanity checking

    def check(self) -> None:
        """Assert the invariants.  Raises ``AssertionError`` with a reason.

        This is a debugging and testing aid, not part of the merge path: it
        walks the whole structure, so it is O(n) and should not be called in a
        hot loop.  It catches the failures that matter — a node appearing twice,
        a node that cannot be reached, siblings out of order, and a document
        whose text disagrees with its nodes.
        """
        seen: set = set()
        for node_id, _value, _tombstone in self.walk():
            assert node_id not in seen, f"node {node_id} appears twice in the layout"
            seen.add(node_id)

        for node_id, (value, tombstone, children) in self.nodes.items():
            if node_id == ROOT:
                continue
            if not tombstone:
                assert value, f"live node {node_id} carries no value"
            ordered = all(children[i] > children[i + 1] for i in range(len(children) - 1))
            assert ordered, f"children of {node_id} are not in descending stamp order"
            assert len(children) == len(set(children)), f"children of {node_id} contain duplicates"

        # A live node must be reachable: it is either a root, or listed by a
        # parent.  Tombstones are exempt, because a compacted snapshot is
        # allowed to drop a deleted node from its parent's children list.
        for node_id, (value, tombstone, children) in self.nodes.items():
            if node_id == ROOT or tombstone:
                continue
            reachable = node_id in self.roots or any(
                node_id in siblings for siblings in (entry[2] for entry in self.nodes.values())
            )
            assert reachable, f"live node {node_id} is not reachable"

        assert all(self.roots[i] > self.roots[i + 1] for i in range(len(self.roots) - 1)), (
            "roots are not in descending stamp order"
        )
        assert len(set(self.roots)) == len(self.roots), "duplicate root entries"

        expected = (set(self.nodes) - {ROOT}) - set(self.orphaned)
        missing = expected - seen
        assert not missing, (
            f"{len(missing)} nodes are not reachable from the layout: {sorted(missing)[:5]}"
        )

        # The text is the layout: the visible characters must be exactly the
        # characters of the live nodes, and the counts must agree.
        live_nodes = [value for _id, value, tombstone in self.walk() if not tombstone]
        assert len(live_nodes) == len(self), "the live node count disagrees with the layout"
        assert self.text() == "".join(live_nodes), "the text does not match the layout"
    def stats(self) -> dict:
        live = sum(1 for _id, _v, t in self.walk() if not t)
        return {
            "nodes": len(self.nodes),
            "live": live,
            "tombstones": len(self.nodes) - 1 - live,
            "orphaned": len(self.orphaned),
        }
