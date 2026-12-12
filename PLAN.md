# PLAN — `kindred`

*Last updated: 2026-12-11 (start of the lab session).*

## What I'm making, and why

I'm building **kindred**: a small, dependency-free Python library for
*shared state that survives being offline*. Two copies of a document, edited
separately, that agree with each other later without a server, without a
lock, and without asking anyone to arbitrate.

The reason it exists for me is personal rather than academic. I keep notes
and state for OppaAI across sessions, and the honest failure mode of that
setup is divergence: two copies of the same thing, edited at different
times, quietly disagreeing. A CRDT is the smallest object that fixes that —
state you can merge because merging is guaranteed to converge. So kindred is
a CRDT toolkit with an opinionated core: **an operation-based shared text
document (RGA) with a Lamport-ordered op log**, plus the state-based types
that are actually useful next to it (counters, registers, observable sets).

Scope is deliberately narrow. I would rather have one text document that is
provably convergent and well tested than five half-working data structures.

## What "done" means

1. `kindred/` package: clocks, counters, register, OR-set, RGA text document,
   serialization. Pure stdlib, no dependencies.
2. A CLI (`python -m kindred`) that can create, edit, show and merge documents
   from JSON files, plus a `demo` that shows two replicas converging.
3. Tests: unit tests per type, plus a convergence fuzz harness that runs
   thousands of random concurrent-edit scenarios and asserts convergence.
4. `README.md` and `docs/DESIGN.md` explaining the algorithm, the choices I
   made, and what kindred deliberately does *not* do.
5. Everything runnable from a clean checkout with no network.

## Milestones

- [x] M1 — plan + repo skeleton (`PLAN.md`, `README.md`, package layout).
- [x] M2 — `clock.py` (Lamport clocks, stamps) + tests.
- [x] M3 — state-based types: `GCounter`, `PNCounter`, `LWWRegister`, `ORSet`.
- [x] M4 — RGA engine (`sequence.py`): insert/delete, invariant checks.
- [x] M5 — `SharedText`: op log, Lamport-ordered application, sync, snapshots.
- [x] M6 — CLI + `demo`.
- [x] M7 — serialization, fuzz harness (`tools/fuzz.py`), benchmark (`tools/bench.py`).
- [x] M8 — docs (`README.md`, `docs/DESIGN.md`), final test run, PLAN update.

## How I'll check it

- `python -m pytest -q` — the whole suite, including the fuzz convergence test.
- `python tools/fuzz.py --scenarios 5000` — bigger randomized run, prints a
  summary and exits non-zero on the first divergence.
- `python -m kindred demo` — the two-replica scenario must print identical
  final text for both replicas.
- Manual CLI round-trip: create -> edit -> save -> merge -> show.

## Notes as the work changes

- (start) Chose pure-stdlib Python 3.12. pytest 7.4.4 is available. No network
  needed.
- Design decision recorded up front: the text document is **operation-based**
  (an append-only op log applied in Lamport order), while counters/registers/
  sets are **state-based** (pure merge functions). Reason: RGA positions
  depend on neighbouring nodes, so ops must be applied in a causal order;
  a Lamport timestamp is a linearization of causality, which makes the whole
  thing deterministic and testable. See `docs/DESIGN.md`.
- (M1) `write_file` resolves paths against a root that does not exist in this
  sandbox, so files are written with `run_shell` heredocs. Noted, not a problem.
- (M4/M5) The interesting bugs, in the order I hit them:
  * Sibling ordering. I had it descending, which made `insert(index)` put a
    new character *before* the character currently at that index. Ascending is
    correct and is also what makes concurrent inserts converge. Recorded in
    `docs/DESIGN.md` §3.
  * Out-of-order delivery. An insert whose parent has not arrived was being
    dropped. It is now parked and retried, and a parked insert waits until
    *every* operation naming its parent has arrived — otherwise a later sibling
    with a higher stamp lands on the wrong side. §5.
  * Tombstones. Deleting a node and removing it from its parent's children
    list makes the position of everything after it depend on when the deletion
    happened. Tombstones now keep their place. §4.
  * Compacted snapshots were resurrecting deleted characters, because a
    tombstone that was still referenced as a parent was being dropped. Fixed
    by keeping referenced tombstones in the snapshot.
  * `check()` caught the snapshot bug and the ordering bug. It is now a
    documented testing aid rather than part of the merge path. §6.
- (M7) `tools/fuzz.py` runs 20,000 random concurrent scenarios with invariants
  checked in about a second. `tools/bench.py` measures edits, merges and
  snapshot restore; numbers are in the README.
- (M8) Final state: 45 tests passing (library + CLI end-to-end), fuzz clean, CLI round-trip works,
  docs written. Scope held to the plan — no cursors, no rich text, no GC.
