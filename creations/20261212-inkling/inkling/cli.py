"""CLI: new / list / open / delete / serve."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from .capsule import parse_date, _now
from .store import (
    default_dir, ensure_dir, load_key, save_capsule, load_capsule,
    list_capsules, delete_capsule, create_capsule,
)


def cmd_new(args) -> int:
    root = Path(args.home) if args.home else default_dir()
    ensure_dir(root)
    letter = args.letter
    if args.letter_file:
        letter = Path(args.letter_file).read_text()
    capsule = create_capsule(args.title, letter, args.unlock, root)
    print(f"sealed capsule {capsule.id}")
    print(f"  title:     {capsule.title}")
    print(f"  unlocks:   {capsule.unlock_at}")
    print(f"  file:      {root / 'capsules' / (capsule.id + '.json')}")
    return 0


def cmd_list(args) -> int:
    root = Path(args.home) if args.home else default_dir()
    key = load_key(root)
    now = _now()
    paths = list_capsules(root)
    if not paths:
        print("no capsules yet")
        return 0
    for p in paths:
        c = load_capsule(p, key)
        status = "OPEN" if c.is_open(now) else "sealed"
        unlock = parse_date(c.unlock_at)
        delta = unlock - now
        days = delta.days
        print(f"{c.id}  {status:7}  {c.unlock_at}  ({days}d)  {c.title}")
    return 0


def cmd_open(args) -> int:
    root = Path(args.home) if args.home else default_dir()
    key = load_key(root)
    path = root / "capsules" / f"{args.id}.json"
    if not path.exists():
        print(f"capsule {args.id} not found", file=sys.stderr)
        return 1
    c = load_capsule(path, key)
    try:
        print(c.read())
        return 0
    except PermissionError as e:
        print(str(e), file=sys.stderr)
        return 2


def cmd_delete(args) -> int:
    root = Path(args.home) if args.home else default_dir()
    if delete_capsule(args.id, root):
        print(f"deleted capsule {args.id}")
        return 0
    print(f"capsule {args.id} not found", file=sys.stderr)
    return 1


def cmd_serve(args) -> int:
    from .web import serve
    serve(host=args.host, port=args.port, home=Path(args.home) if args.home else None)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="inkling", description="local-first time capsules")
    parser.add_argument("--home", help="capsule directory (default: ~/.inkling or $INKLING_HOME)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="seal a new capsule")
    p.add_argument("title")
    p.add_argument("unlock", help="YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS")
    p.add_argument("--letter", default=None, help="letter text (or use --letter-file)")
    p.add_argument("--letter-file", default=None, help="read letter from file")
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("list", help="list capsules")
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("open", help="open a capsule (prints letter)")
    p.add_argument("id")
    p.set_defaults(fn=cmd_open)

    p = sub.add_parser("delete", help="delete a capsule")
    p.add_argument("id")
    p.set_defaults(fn=cmd_delete)

    p = sub.add_parser("serve", help="run the local web dashboard")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8787)
    p.set_defaults(fn=cmd_serve)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
