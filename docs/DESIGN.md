# Design notes for kindred

These are the choices I made and the reasons for them. Written for myself
first: if I come back to this in six months and wonder why the text document
looks like this, this is where the answer is.

## 1. Operation-based for text, state-based for everything else

Counters, registers and sets are **state-based**: each replica holds a value,
and merging is a pure function of two values. `GCounter` merges by taking a
maximum per replica; it is commutative, associative and idempotent, and that
is the whole story.

Text is **operation-based**: every edit is an operation in an append-only log,
stamped with a Lamport clock, and operations are applied in stamp order.

The reason is causal dependency. In an RGA, where a character sits depends on
its siblings, and its siblings depend on their own parents. If two operations
arrive out of causal order and are applied naively, the layout depends on the
arrival order — which is exactly what a CRDT is supposed to eliminate. A
Lamport stamp is a total order that respects causality, so sorting by it is a
valid linearization, and every replica computes the same one.

The cost is that the log grows forever. I accepted that: a compacted snapshot
is available (`save(compact=True)`), and the log remains the source of truth.

## 2. Stamps are `(counter, node)` pairs

A counter alone ties when two replicas pick the same number, which happens
constantly with Lamport clocks. The node id breaks the tie without any
coordination, so the ordering is total and identical on every replica. The
empty string is reserved for `ROOT`, the virtual node at the beginning of the
document, so "insert at the start" means "insert after the root" rather than
"insert at index 0".

## 3. Siblings are kept in ascending stamp order

This is the one that took the longest to get right, and the reason is worth
writing down.

`insert(index, text)` means: put the first character *after* the node currently
at `index-1`. A character typed now carries a higher stamp than everything
already in the document, so if siblings were sorted **descending**, the new
character would land *before* the character currently at that index — which is
not what the caller asked for. Sorting **ascending** puts a new character
immediately after its parent, which is the position the index refers to, and
it also makes concurrent inserts converge: two replicas that each place a node
after the same parent agree on the order, because the order is by stamp.

A multi-character insert is expanded into one operation per character. The
first character is typed after the node at `index-1`; every later character is
typed after the character just inserted. That keeps a typed word in order and
makes the result independent of arrival order.

## 4. Deletes are tombstones that keep their place

A delete marks a node rather than removing it, and the tombstone **stays in
its parent's children list**. Removing it from the list would make the position
of everything after it depend on when the deletion happened — an arrival-order
dependence again. Keeping the tombstone in place means its neighbours keep a
stable relative order.

The tombstone also keeps its character value. That is deliberate: a compacted
snapshot needs to tell a deleted node apart from a node that was never used.

## 5. Out-of-order delivery is parked, not dropped

An operation can arrive before the node it refers to. Two cases:

* an insert whose parent has not arrived;
* a delete whose target has not arrived.

Both are parked in `pending` and retried when the missing node lands. A parked
insert is only placed once **every** operation that names its parent has
arrived, including the ones parked here. That is what makes the layout depend
only on the *set* of operations: if a child could be placed the moment its
parent landed, a sibling carrying a higher stamp would end up on the wrong
side of it.

## 6. `check()` is a testing aid, not part of the merge path

`RGA.check()` walks the whole structure and asserts the invariants: no node
twice, every live node reachable, siblings in order, no duplicate roots, the
text agreeing with the layout. It is O(n) and is not called during merges.
It earned its place twice while building this: once when a snapshot silently
resurrected a deleted character, and once when a sorting direction was wrong.

## 7. Performance, and what I decided not to do about it

I tried caching the list of live nodes in the RGA, because insertion asks for
it once per character and a walk is O(n) — which would make typing a word of
length *m* into a document of length *n* cost O(n*m). The cache made typing
*faster* in isolation but made the mixed edit/delete benchmark slightly worse,
because every edit invalidates it and the invalidation costs more than the
walk it saves. I removed it rather than keep a mechanism that does not pay.

The honest summary: merges and snapshot restore are linear in the document and
dominate the cost; single edits are cheap. That is the expected shape for a
CRDT, and it is the trade I made deliberately.

## 8. What I would do next

* **Stable identity per character**, so a cursor can follow text across merges.
  Without it, `SharedText` converges but cannot tell you where the other
  person is typing.
* **Garbage collection.** Tombstones accumulate. A real system needs a
  compaction that is safe against operations that still reference old nodes.
* **A transport.** `exchange` takes replicas in memory. Moving them between
  machines is left to JSON files, which is enough here and not enough for a
  real product.

## 9. Testing strategy

Unit tests per type, plus `tools/fuzz.py`: random concurrent edit sessions,
random interleavings, and an assertion that every replica ends with the same
text. The fuzz harness is the part I trust, because the property it checks —
order-insensitivity — is the property everything else depends on.
