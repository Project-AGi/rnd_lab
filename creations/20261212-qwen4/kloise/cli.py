"""kloise.cli — the printing press, from a shell.

    kloise press "grace" --size 90
    kloise rain  "let go"  --spread 1.2 --seed 7
    kloise list

Every machine is a subcommand with the same shared flags, so a frame can be
reproduced exactly from a command line. ``--out`` writes a PNG; without it the
frame is described on stdout only, which makes the CLI safe to pipe.
"""

from __future__ import annotations

import argparse
from typing import List, Optional

from . import __version__
from .machines import MACHINES, MachineParams, machine_names, run
from .press import list_fonts

DEFAULT_WIDTH = 900
DEFAULT_HEIGHT = 460

# Per-machine sheet defaults and extra flags.
PROFILES = {
    "press": {"width": 900, "height": 460},
    "rain": {"width": 900, "height": 620},
    "water": {"width": 900, "height": 560},
    "decay": {"width": 900, "height": 300},
    "swarm": {"width": 900, "height": 560},
    "stack": {"width": 900, "height": 620},
    "specimen": {"width": 1000, "height": 640},
}

EXTRA_FLAGS = {
    "stack": [
        ("--leading", dict(type=float, default=1.35, metavar="F", help="line spacing as a multiple of line height")),
        ("--fade", dict(type=float, default=0.75, metavar="F", help="how much ink the lower lines lose")),
        ("--align", dict(choices=["centre", "left", "right"], default="centre", help="horizontal alignment")),
    ],
    "specimen": [
        ("--columns", dict(type=int, default=3, metavar="N", help="tiles per row")),
        ("--caption", dict(type=float, default=0.22, metavar="F", help="caption size relative to the word")),
    ],
    "press": [
        ("--align", dict(choices=["centre", "left"], default="centre", help="horizontal alignment")),
        ("--double-strike", dict(action="store_true", help="print the line twice (ink compounds)")),
        ("--bleed", dict(type=float, default=0.0, metavar="SIGMA", help="blur the ink in the fibre")),
        ("--vignette", dict(type=float, default=0.0, metavar="S", help="darken the sheet edges")),
    ],
    "rain": [
        ("--spread", dict(type=float, default=1.0, metavar="F", help="how far letters fall (default 1.0)")),
        ("--drift", dict(type=float, default=1.0, metavar="F", help="randomness of the fall")),
        ("--thinning", dict(type=float, default=0.75, metavar="F", help="how much ink is lost as they fall")),
    ],
    "water": [
        ("--waterline", dict(type=float, default=0.55, metavar="F", help="waterline position, 0..1")),
        ("--squash", dict(type=float, default=0.75, metavar="F", help="vertical squeeze of the reflection")),
        ("--wobble", dict(type=float, default=6.0, metavar="PX", help="sideways slide of the reflection")),
        ("--fade", dict(type=float, default=0.55, metavar="F", help="how fast the reflection dies")),
    ],
    "decay": [
        ("--amount", dict(type=float, default=0.45, metavar="F", help="how much is abraded away")),
        ("--direction", dict(choices=["x", "y", "diag", "radial"], default="x", help="where the loss begins")),
        ("--grain", dict(type=float, default=2.0, metavar="PX", help="coarseness of the abrasion")),
    ],
    "swarm": [
        ("--curve", dict(choices=["wave", "arc", "circle", "spiral"], default="wave", help="the curve letters follow")),
        ("--amplitude", dict(type=float, default=0.18, metavar="F", help="height of the wave")),
        ("--no-rotate", dict(action="store_true", help="keep letters upright")),
        ("--repeat", dict(type=int, default=1, metavar="N", help="print the line N times along the curve")),
    ],
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kloise",
        description="kloise - a small printing engine that treats language as material.",
        epilog=(
            "examples:\n"
            '  kloise press "grace" --size 90 --out grace.png\n'
            '  kloise rain "let go" --spread 1.3 --seed 7 --out rain.png\n'
            '  kloise water "reflection" --wobble 9 --fade 0.7\n'
            '  kloise decay "almost" --amount 0.6 --direction diag\n'
            '  kloise swarm "orbit" --curve circle --rotate\n'
            "\nFonts available: " + ", ".join(list_fonts()) + "\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"kloise {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    subparsers.add_parser("list", help="list machines and fonts")

    for name, (function, summary) in MACHINES.items():
        machine = subparsers.add_parser(name, help=summary, description=summary)
        machine.add_argument("text", help="the text to set")
        machine.add_argument("--out", metavar="PATH", help="write a PNG to PATH")
        machine.add_argument("--width", type=int, default=PROFILES[name]["width"], help="sheet width in px")
        machine.add_argument("--height", type=int, default=PROFILES[name]["height"], help="sheet height in px")
        machine.add_argument("--size", type=float, default=72.0, metavar="PX", help="font size in px")
        machine.add_argument("--margin", type=int, default=40, help="sheet margin in px")
        machine.add_argument("--ink", type=float, default=0.92, help="ink density 0..1")
        machine.add_argument("--tone", type=float, default=0.95, help="paper lightness 0..1")
        machine.add_argument("--fiber", type=float, default=0.02, help="paper texture 0..0.2")
        machine.add_argument("--seed", type=int, default=0, help="seed (only source of randomness)")
        machine.add_argument("--font", default="dejavu", help="font name or path")
        machine.add_argument("--tracking", type=float, default=0.0, help="extra space between letters")
        machine.add_argument("--colour", nargs=3, type=float, metavar="R G B", help="ink colour, 0..1 each")
        machine.add_argument("--quiet", action="store_true", help="do not describe the frame")
        for flag, kwargs in EXTRA_FLAGS[name]:
            machine.add_argument(flag, **kwargs)

    return parser


def _params(args: argparse.Namespace) -> MachineParams:
    return MachineParams(
        size=args.size,
        margin=args.margin,
        ink=args.ink,
        tone=args.tone,
        fiber=args.fiber,
        seed=args.seed,
        font=args.font,
        colour=tuple(args.colour) if getattr(args, "colour", None) else None,
        tracking=args.tracking,
    )


def _kwargs(args: argparse.Namespace, name: str) -> dict:
    kwargs = {"width": args.width, "height": args.height}
    if name == "press":
        kwargs["align"] = args.align
        kwargs["double_strike"] = args.double_strike
        kwargs["bleed"] = args.bleed
        kwargs["vignette"] = args.vignette
    elif name == "rain":
        kwargs["spread"] = args.spread
        kwargs["drift"] = args.drift
        kwargs["thinning"] = args.thinning
    elif name == "water":
        kwargs["waterline"] = args.waterline
        kwargs["squash"] = args.squash
        kwargs["wobble"] = args.wobble
        kwargs["fade"] = args.fade
    elif name == "decay":
        kwargs["amount"] = args.amount
        kwargs["direction"] = args.direction
        kwargs["grain"] = args.grain
    elif name == "stack":
        kwargs["leading"] = args.leading
        kwargs["fade"] = args.fade
        kwargs["align"] = args.align
    elif name == "specimen":
        kwargs["columns"] = args.columns
        kwargs["caption"] = args.caption
    elif name == "swarm":
        kwargs["curve"] = args.curve
        kwargs["amplitude"] = args.amplitude
        kwargs["rotate"] = not args.no_rotate
        kwargs["repeat"] = args.repeat
    return kwargs


def _cmd_list() -> int:
    print("machines:")
    width = max(len(name) for name in machine_names())
    for name in machine_names():
        print(f"  {name:<{width}}  {MACHINES[name][1]}")
    print("\nfonts:")
    for font in list_fonts():
        print(f"  {font}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command in (None, "list"):
        if args.command is None:
            parser.print_help()
            return 0
        return _cmd_list()

    if args.command not in MACHINES:
        parser.error(f"unknown command {args.command!r}")

    params = _params(args)
    kwargs = _kwargs(args, args.command)
    frame = run(args.command, args.text, params=params, **kwargs)

    if args.out:
        frame.paper.save(args.out)
        print(f"wrote {args.out}  {frame.width}x{frame.height}")
    if not args.quiet:
        print(frame.describe())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
