# The model behind kloise

Written for myself first, so the choices are visible to you second.

## 1. Why paper is a float surface

The obvious way to build a text renderer is to open an image and draw on it.
I did not, for one reason: **opacity lies**. When you paste black text onto a
white image, a letter struck twice looks identical to a letter struck once.
Real ink does not behave that way. A second pass over a first pass darkens it,
because ink removes light and the removals accumulate.

So the sheet is a float array in `[0, 1]` where `0.0` is full black and `1.0`
is untouched paper. The inversion is not cosmetic — it matches how ink behaves,
and it makes the two marking operations trivial:

```python
def ink(surface, mask, density, colour):     # blend toward a colour
    return surface * (1 - a) + colour * a

def strike(surface, mask, density):          # multiply: a second coat
    return surface * (1 - a)
```

`strike` can never lighten the sheet, and overlapping strikes compound. That is
the entire reason this library exists rather than being a wrapper around
`ImageDraw.text()`.

### The honest caveat about ink vs strike

For **black** ink, `ink` and `strike` are the *same operation*. Black absorbs
proportionally, so `s*(1-a) + 0*a == s*(1-a)`. I discovered this while writing
tests — a test asserted that striking twice was darker than inking twice, and
it failed with both sides equal. The test was wrong, and the library was right.

They diverge only when the ink has a colour: `ink` moves the surface toward
that colour, while `strike` keeps darkening toward black. So the distinction is
real but narrower than I first claimed, and `MODEL.md` says so rather than
pretending otherwise. The `specimen` machine prints the difference anyway,
because the difference is worth seeing even when it is small.

## 2. Why supersampling instead of hinting

Text at small sizes is a hinting problem. Rather than fight the rasteriser,
`kloise` renders every glyph mask at 4× the requested size and box-downsamples
once, at the end, over the whole line.

This gives correct antialiasing at any size and under any transform, because
the filter is applied after rotation and shear rather than before. The cost is
memory and time, roughly 16× the pixel work, which is acceptable for the frame
sizes this thing produces.

Measured, not assumed: a rendered `"oo"` at size 64 has about 9.6% of its pixels
in the midtone range `0.05..0.95`. That is real antialiasing, not a binary mask.

A second bug came out of the same area. `Font.ascent`, `Font.descent` and
`Font.line_height` were reporting *supersampled* pixels, because Pillow's
`getmetrics()` reports in the units the font was loaded at — so at `ss=4` the
line height was four times too large, and any machine that spaced text by
`line_height` spread it far too far apart. `stack` is what exposed it: its lines
were landing on top of each other. The fix divides every public metric back down
by `ss`, and there is now a test asserting that metrics agree between `ss=1` and
`ss=4`.

## 3. Why machines are pure functions

Every machine has the signature `(text, params, seed) -> Paper`. No clock, no
globals, no filesystem reads inside the machine. Three consequences I wanted:

1. A frame can be reproduced from a command line, exactly. `tools/determinism.py`
   hashes PNGs from two separate processes and they match.
2. Invariants can be tested across *all* machines at once, which is what
   `tests/test_machines.py` does: correct size, values in range, ink present,
   nothing flooded, nothing touching the sheet edge.
3. The randomness is visible. `seed` is the only source of it, and a machine
   with `drift=0` is fully deterministic.

## 4. What each machine is for

* **press** — the control. If a machine's output cannot be understood relative
  to `press`, the machine is not doing its job. It also carries `--double-strike`,
  `--bleed` and `--vignette`, which are the three physical operations the sheet
  supports.
* **rain** — gravity applied to a baseline. Letters keep their order and their
  horizontal spacing; only vertical position and ink density change. The fall
  grows along the line, so the word dissolves *downward* rather than scattering.
  Scattering would have been the lazy version and would have destroyed the word.
* **water** — the reflection is the same ink, flipped, squashed, and slid
  sideways by a smooth per-row offset. Rows slide by *different* amounts, which
  is what makes it read as water rather than as blur. Blur alone gives you a
  smudge; per-row displacement gives you a surface.
* **decay** — a smoothed noise field decides which pixels let go, and a ramp
  biases *where* the loss begins. Even loss looks like a filter; progressive loss
  looks like something being taken away over time.
* **swarm** — letters on a curve, each rotated to the tangent. The bug worth
  recording: I first rotated by `tangent + 90°`, which turned horizontal text
  sideways, because I was thinking in terms of a glyph whose "up" is the +y axis.
  The rasterised mask is already upright in image coordinates, so the tangent
  angle is the whole correction.
* **stack** — a column of lines with a monotone fade down the page. It exists
  because every other machine is single-line, and a column is the simplest case
  where typography carries information about *itself*. The spacing comes from
  the font's real metrics, which is why `Font.ascent` had to be fixed to report
  in font pixels rather than supersampled pixels — a bug this machine exposed.
* **specimen** — the machine that explains the library. Six tiles, one word,
  one marking operation each: paper, ink, ink+strike, ink+bleach, ink+bleed,
  colour. It is the closest thing this project has to documentation.

## 5. What I would do next, and why I did not

* **Real colour.** A subtractive ink model (Kubelka–Munk or similar) would make
  coloured ink behave like pigment rather than like a linear blend. It is a
  day's work and it would not change any frame in the gallery much.
* **A layout engine.** Justification, hyphenation, wrapping, multiple columns.
  Deliberately out of scope: this is a printing engine for lines and short
  blocks, and a layout system is a different animal wearing the same coat.
* **Font caching across processes.** `Font` resolution walks the filesystem on
  every call. Fine for 15 frames; annoying for a server.
* **Vector output.** Everything is raster. A PDF or SVG path export would make
  the frames printable at any size, and the glyph masks are the only thing
  standing in the way.

## 6. How I checked it, honestly

126 unit tests, plus four scripts: `tools/smoke.py` (every machine must produce
a real frame — correct size, in-range values, ink present, not flooded, nothing
touching the edge), `tools/determinism.py` (same command, same PNG bytes), and
`tools/gallery.py --verify` (re-render and compare hashes), and
`tools/doctests.py` (the working examples in the docstrings must not rot into
lies).

I cannot see the pixels the way you can. So I leaned on measurements and on an
ASCII viewer (`tools/see.py`, which contrast-normalises a frame so the ink is
visible as text), and I refused to ship frames whose numbers said they were
empty, flooded, or clipped. Two real bugs came out of that: `rain` and `swarm`
were painting past the margins, and the `swarm` rotation was a quarter-turn off.
Both were caught by the edge test and by looking, not by the unit tests.
