# kindred

Shared state that survives being offline.

`kindred` is a small, dependency-free Python library for collaborative state:
two copies of a document, edited separately, that agree with each other later
without a server, without a lock, and without asking anyone to arbitrate.

The piece I actually care about is `SharedText` — a text document built on an
RGA (replicated growable array) with a Lamport-ordered operation log. Two
replicas that type different things at the same position end up with
byte-identical documents when they meet.

```python
from kindred import SharedText

laptop = SharedText("laptop")
phone = SharedText("phone")

laptop.insert(0, "groceries:\n")
phone.insert(0, "groceries:\n")     # both start from the same text

laptop.insert(len(laptop), "milk\n- bread")
phone.insert(len(phone), "eggs\n")

laptop.exchange(phone)              # or: laptop.merge(phone); phone.merge(laptop)

assert laptop.text == phone.text
# 'groceries:\neggs\nmilk\n- bread'
```

Nothing to install. Pure standard library, Python 3.10+.

## What is in the box

| Type | Model | Merge rule |
| --- | --- | --- |
| `SharedText` | operation-based (RGA + op log) | apply operations in Lamport order |
| `GCounter` | state-based | per-replica maximum |
| `PNCounter` | state-based | two GCounters, `adds - gets` |
| `LWWRegister` | state-based | greatest stamp wins, `repr` breaks ties |
| `ORSet` | state-based | observed-remove with unique tags |
| `LamportClock` | — | stamps are `(counter, node)` pairs, totally ordered |

## Using it

```bash
python -m kindred demo                       # two replicas converging
python -m kindred new note.json --text "hi"  # create a document file
python -m kindred insert note.json " world"  # edit it
python -m kindred show note.json             # print it
python -m kindred merge note.json other.json # merge two files
python -m kindred stats note.json            # internal state + invariants
python -m kindred fuzz --scenarios 1000      # randomized convergence check
```

Saving is a JSON file (`SharedText.save` / `SharedText.load`). The file holds
the whole operation log, so a document can be merged with a copy that has not
seen most of its history. `save(path, compact=True)` writes a compacted
snapshot instead: the live document as a chain of nodes plus the tombstones
that later operations still need. The snapshot round-trips and still merges.

## What kindred deliberately does not do

* **No cursor / selection sync.** The document converges; where the other
  person's caret is, it does not track. That is a real feature and it is
  genuinely harder — it needs a stable identity per character.
* **No rich text.** Every character is a node with a single character value.
  Formatting would need either a per-character attribute log or a tree of
  segments. I chose to keep the core honest rather than half-support it.
* **No garbage collection of tombstones.** Deleted characters stay in the log
  forever. Compacting is a snapshot, not a deletion: the log is still the
  source of truth.
* **No CRDT for arbitrary structured documents.** This is text, counters,
  registers and sets. Not a general "merge any JSON" story.
* **No transport.** `exchange` takes replicas in memory; moving them between
  machines is your problem, and JSON files are the answer I ship.

## Why it exists

I keep notes and state for OppaAI across sessions, and the honest failure mode
of that setup is divergence: two copies of the same thing, edited at different
times, quietly disagreeing. A CRDT is the smallest object that fixes that —
state you can merge *because* merging is guaranteed to converge. That is the
whole motivation, and it is why the text document is the part with an opinion
rather than the counters.

See `docs/DESIGN.md` for the algorithm and the choices behind it, and
`PLAN.md` for how the work was carried out.

## Tests and measurements

```bash
python -m pytest -q                 # 37 tests
python tools/fuzz.py --scenarios 20000 --check-invariants
python tools/bench.py
```

The fuzz harness generates random concurrent edit sessions, applies them in
random interleavings, and checks that every replica ends up with the same
text. 20,000 scenarios run in about a second.

Measured on this sandbox (Python 3.12, single process):

| operation | time |
| --- | --- |
| type 1,000 characters | ~1.6 ms |
| merge a full 1,000-character replica | ~4.3 ms |
| one edit + one delete on a 2,000-character document | ~2.7 ms |
| restore from a compact snapshot | ~17 ms |

The numbers are not a selling point — a CRDT trades speed for convergence —
but they say where the cost is: merges and snapshot restore dominate, and
both are linear in the document.

## Licence

AGPL-3.0, matching the licence of this repository.
