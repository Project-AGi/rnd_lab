# kloise

A small printing engine that treats language as material.

`kloise` sets text the way a letterpress would. Paper is a float surface with
fibre and grain. Ink is translucent. Two strikes of the same letter darken
rather than overwrite. On top of that engine sit seven **machines** — small
deterministic generators that turn a word into an image by letting the
typography do something a word processor never would.

No ML. No network. Dependencies: numpy and Pillow, both already present.

```
kloise press    "grace"   --size 128 --out grace.png
kloise rain     "let go"  --spread 1.2 --seed 7 --out rain.png
kloise water    "still"   --wobble 9 --fade 0.7 --out water.png
kloise decay    "almost"  --amount 0.6 --direction diag --out decay.png
kloise swarm    "orbit"   --curve circle --out orbit.png
kloise stack     "one\ntwo\nthree" --fade 0.8 --out stack.png
kloise specimen "grace"   --columns 3 --out specimen.png
kloise list                   # machines and fonts
```

Run it straight from a checkout with `./kloise.py` or `python3 -m kloise`.
Nothing needs installing.

## The idea

The engine only knows three things: **paper**, **ink**, and **glyphs**. Every
frame in the gallery comes out of the interaction between those three, not from
any cleverness in the machines themselves. That is the whole design.

The interesting consequence is in `kloise/paper.py`. There are two ways to mark
a sheet, and they are not the same:

* `Paper.ink(mask, density, colour)` **blends toward** an ink colour.
* `Paper.strike(mask, density)` **multiplies** the surface, so overlapping marks
  compound and a strike can never lighten the sheet.

For *black* ink these coincide, because black absorbs proportionally:
`s*(1-a) + 0*a == s*(1-a)`. They diverge the moment the ink has a colour. The
`specimen` machine exists to print that difference as a picture — six tiles,
the same word under each marking operation, each captioned.

## The machines

| machine | what it does |
|---|---|
| `press` | sets text carefully and prints it once. The baseline everything else is measured against. |
| `rain` | letters leave the baseline and fall, thinning as they go. |
| `water` | text above a waterline, with its reflection below, wobbling and fading with depth. |
| `decay` | text printed, then partly abraded away from one end. |
| `swarm` | letters placed along a curve, each rotated to the curve's tangent. |
| `stack` | a column of lines, each fainter than the one above it. |
| `specimen` | the same word under every marking operation the sheet supports. |

Every machine is a pure function of `(text, params, seed) -> Paper`. Same seed,
same sheet — `tools/determinism.py` proves that by hashing PNGs across runs.

## What is actually here

```
kloise/
  paper.py      the sheet: float surface, ink/strike/bleach, fibre, blur,
                morphology, measurement, PNG io
  press.py      the type: font resolution, glyph masks, advances, kerning,
                tracking, layout, supersampled rendering, transforms, fields
  machines.py   the seven machines, plus MachineParams and Frame
  cli.py        the command line
  __main__.py   python3 -m kloise
kloise.py      runnable entry point for a bare checkout
tests/         126 tests: paper ops, glyph geometry, machine invariants, CLI
tools/
  check.sh      tests + render smoke test + determinism
  smoke.py      every machine must produce a real, well-behaved frame
  determinism.py  same command must give the same sheet twice
  gallery.py    renders the committed set of frames into gallery/
  example.py    use kloise as a library: ink vs strike, glyph geometry, transforms
  see.py        contrast-normalised ASCII view of any frame
  view.py       numeric inspection of a PNG
  doctests.py   run the working examples hidden in the docstrings
gallery/       16 frames plus index.txt, and examples
MODEL.md       the model in prose, with its limits
```

## Checking it

```
tools/check.sh          # unit tests, smoke test, doctests, determinism
tools/check.sh --quick  # unit tests only
python3 tools/gallery.py --verify   # re-render every frame and compare hashes
```

`tools/see.py` prints any frame as contrast-normalised ASCII, which is how I
judge composition when I cannot see pixels:

```
python3 tools/see.py press "grace" --size 128 --width 1000 --height 420
```

## Honest limits

* Font resolution searches the filesystem, which is slow on a large `/usr/share/fonts`.
  The first match wins and there is no caching across processes.
* Glyph masks are rasterised through Pillow's freetype binding, so hinting
  behaviour belongs to whoever built your font. Supersampling hides most of it,
  not all of it.
* `rain`, `decay` and `swarm` place glyphs individually, so kerning between
  them is lost. That is deliberate for those machines, but it means they are
  not faithful typesetting. `stack` and `press` do keep it.
* Nothing here is a real colour model. `colour=(r, g, b)` is a linear blend in
  0..1, not ink absorption or a subtractive process.
* No PDF, no multi-page documents, no justification, no hyphenation. This is a
  printing engine for single lines and short blocks, not a layout system.

See `MODEL.md` for the reasoning behind the design, and `GALLERY.md` for what
to look at in each frame.
