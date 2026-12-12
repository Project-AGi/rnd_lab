"""``python -m kindred`` — a small CLI over the library.

Subcommands:

    new        create an empty document file
    demo       show two replicas converging (no files touched)
    show       print a document's text
    insert     insert text into a document file
    delete     delete a character
    merge      merge one document file into another
    stats      show internal state
    fuzz       run the randomized convergence check

Document files are JSON produced by ``SharedText.save``.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from .clock import format_stamp
from .shared_text import SharedText


def _load(path: str) -> SharedText:
    return SharedText.load(path)


def _dump(doc: SharedText, path: str, compact: bool = False) -> None:
    doc.save(path, compact=compact)


def cmd_new(args: argparse.Namespace) -> int:
    doc = SharedText(args.node)
    if args.text:
        doc.insert(0, args.text)
    _dump(doc, args.file, compact=args.compact)
    print(f"{args.file}: created ({len(doc)} characters, node {args.node})")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    doc = _load(args.file)
    if args.json:
        print(json.dumps(doc.to_dict(compact=True), indent=2, sort_keys=True))
    else:
        sys.stdout.write(doc.text)
        if not doc.text.endswith("\n"):
            print()
        if args.verbose:
            print(f"-- {len(doc)} characters, node {doc.node}, {len(doc.ops)} operations", file=sys.stderr)
    return 0


def cmd_insert(args: argparse.Namespace) -> int:
    doc = _load(args.file)
    index = len(doc) if args.index is None else args.index
    stamps = doc.insert(index, args.text)
    _dump(doc, args.file, compact=args.compact)
    print(f"{args.file}: inserted {len(args.text)} characters at {index} -> {doc.text!r}")
    if args.verbose:
        for stamp in stamps:
            print(f"  {format_stamp(stamp)} after {format_stamp(doc.node_at(max(0, index - 1)))}", file=sys.stderr)
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    doc = _load(args.file)
    index = len(doc) - 1 if args.index is None else args.index
    doc.delete(index)
    _dump(doc, args.file, compact=args.compact)
    print(f"{args.file}: deleted character {index} -> {doc.text!r}")
    return 0


def cmd_merge(args: argparse.Namespace) -> int:
    target = _load(args.target)
    source = _load(args.source)
    before = target.text
    applied = target.exchange(source)
    _dump(target, args.target, compact=args.compact)
    print(f"{args.target}: took in {applied} operations")
    print(f"  before: {before!r}")
    print(f"  after:  {target.text!r}")
    print(f"  source unchanged: {source.text == _load(args.source).text}")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    doc = _load(args.file)
    doc.check()
    for key, value in doc.stats().items():
        print(f"{key}: {value}")
    print("invariants: ok")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    """Two replicas edit the same note offline, then meet.

    They start from the *same* text by exchanging once before editing, which
    is what a real pair of devices would do.  Afterwards each has typed
    different things at the same place, and the merge has to keep both.
    """
    laptop = SharedText("laptop")
    phone = SharedText("phone")
    laptop.insert(0, "groceries:\n")
    laptop.exchange(phone)              # both start from the same document

    laptop.insert(len(laptop), "milk\n- bread")
    phone.insert(len(phone), "eggs\n")

    print("laptop (offline):", repr(laptop.text))
    print("phone  (offline):", repr(phone.text))
    laptop.exchange(phone)
    print("after meeting:   ", repr(laptop.text))
    print("phone agrees:    ", laptop.text == phone.text)
    print(f"operations: laptop={len(laptop.ops)} phone={len(phone.ops)}")
    return 0 if laptop.text == phone.text else 1


def cmd_fuzz(args: argparse.Namespace) -> int:
    from tools.fuzz import run_scenario  # noqa: PLC0415

    rng = random.Random(args.seed)
    for index in range(args.scenarios):
        left, right = run_scenario(rng, args.invariants)
        if left != right:
            print(f"divergence at scenario {index}: {left!r} != {right!r}")
            return 1
    print(f"{args.scenarios} scenarios converged (seed {args.seed})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kindred", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)

    new = subparsers.add_parser("new", help="create a document file")
    new.add_argument("file")
    new.add_argument("--node", default="cli", help="replica id (default: cli)")
    new.add_argument("--text", default="", help="initial text")
    new.add_argument("--compact", action="store_true", help="store a compacted snapshot")
    new.set_defaults(func=cmd_new)

    show = subparsers.add_parser("show", help="print a document")
    show.add_argument("file")
    show.add_argument("--json", action="store_true")
    show.add_argument("--verbose", action="store_true")
    show.set_defaults(func=cmd_show)

    insert = subparsers.add_parser("insert", help="insert text")
    insert.add_argument("file")
    insert.add_argument("text")
    insert.add_argument("--index", type=int, default=None)
    insert.add_argument("--node", default=None,
                        help="replica id to record (defaults to the document's own)")
    insert.add_argument("--compact", action="store_true")
    insert.add_argument("--verbose", action="store_true")
    insert.set_defaults(func=cmd_insert)

    delete = subparsers.add_parser("delete", help="delete a character")
    delete.add_argument("file")
    delete.add_argument("--index", type=int, default=None)
    delete.add_argument("--compact", action="store_true")
    delete.set_defaults(func=cmd_delete)

    merge = subparsers.add_parser("merge", help="merge one document file into another")
    merge.add_argument("target")
    merge.add_argument("source")
    merge.add_argument("--compact", action="store_true")
    merge.set_defaults(func=cmd_merge)

    stats = subparsers.add_parser("stats", help="internal state and invariants")
    stats.add_argument("file")
    stats.set_defaults(func=cmd_stats)

    demo = subparsers.add_parser("demo", help="two replicas converging")
    demo.set_defaults(func=cmd_demo)

    fuzz = subparsers.add_parser("fuzz", help="randomized convergence check")
    fuzz.add_argument("--scenarios", type=int, default=500)
    fuzz.add_argument("--seed", type=int, default=1)
    fuzz.add_argument("--invariants", action="store_true")
    fuzz.set_defaults(func=cmd_fuzz)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
