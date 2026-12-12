# The gallery

Sixteen frames, all reproducible. Regenerate the whole set with:

```
python3 tools/gallery.py            # writes gallery/*.png and gallery/index.txt
python3 tools/gallery.py --verify   # re-renders and compares hashes instead
```

`gallery/index.txt` records the exact parameters behind each file.

A note on how to look at these. The paper is deliberately pale and the ink
translucent, so on a bright screen the frames can look almost empty. They are
not. Open them at full size, or use the ASCII viewer, which contrast-normalises
a frame so the ink becomes legible:

```
python3 tools/see.py press "grace" --size 128 --width 1000 --height 420
```

## 01-press-grace.png — the baseline

The word set at a size solved to fill 86% of the sheet width, printed once, on
paper with fibre. This is the control frame. Everything else in the gallery is
measured against it: if you cannot understand a machine's output while holding
`press` in mind, the machine is not doing its job.

What to look at: the edges of the letters. They are antialiased by supersampling
— the glyph masks are rasterised at 4× and box-filtered down once, after layout
— so the curves are smooth rather than staircased. And the paper is not flat
white; there is low-frequency mottling under the type.

## 02-press-double.png — the second strike

The same machine with `--double-strike`. The line is inked, then struck again
over the same letters.

What to look at: the ink is *darker and denser*, not merely repainted. This is
the difference between `strike` (multiply, compounds) and pasting opaque pixels
(which cannot). It is also the frame where the honest caveat shows: for black
ink, `ink` and `strike` are the same operation, so this frame is really
"darker than 01", and that is what it is.

## 03-press-bleed.png — ink left alone in the fibre

`--bleed 2.2 --vignette 0.18`. The ink is blurred after it is laid down, and the
edges of the sheet are darkened.

What to look at: the letter edges have lost their crispness while their mass is
conserved — blur spreads ink, it does not remove it. The vignette is a separate
operation entirely, darkening the border as if the sheet had been handled.

## 04-rain-let-go.png — gravity applied to a baseline

Letters leave the baseline and fall. Each letter keeps its order and its
horizontal spacing; only its vertical position and its ink density change. The
fall grows along the line, and the ink thins as it goes.

What to look at: the word is still readable, which is the point. The lazy version
of this machine would have scattered the letters randomly and destroyed the word.
Keeping the spacing means you read "let go" *and* see it let go.

## 05-rain-heavy.png — the same, further

A longer fall with more of the ink lost on the way down (`--thinning 0.9`).

What to look at: the lower letters are pale, not absent. They are still there,
just carrying less. Compare the top of the fall with the bottom of it in the same
frame — the difference is a gradient, not a cut-off.

## 06-water-still.png — a word and its reflection

Text above a waterline; below it, the same ink flipped, squashed to 75%, and
slid sideways by a smooth per-row offset.

What to look at: the reflection is *displaced*, not blurred. Each row moves by a
different amount, following a sine, which is what makes it read as a surface
rather than as a smudge. Blur alone would give you a grey smear; per-row
displacement gives you water. The reflection also fades with depth, so the far
end dies out before the near end.

## 07-water-rough.png — the same on rough water

`--wobble 13 --fade 0.75 --waterline 0.5`. Same machinery, more violence.

What to look at: how little survives. The reflection is broken into fragments and
most of it is gone within a short distance below the line. The word above is
untouched, because the machine only disturbs what is below the waterline.

## 08-decay-almost.png — a line losing itself

Text printed, then abraded. A smoothed noise field decides which pixels let go;
a ramp biases *where* the loss begins, so the damage progresses from one end.

What to look at: the left end is nearly whole and the right end is nearly gone,
with the boundary between them irregular rather than straight. Even loss would
look like a filter was applied; progressive loss looks like something being taken
away over time.

## 09-decay-far.png — most of it gone

`--amount 0.8 --direction diag`. The word "gone" is 80% abraded along a diagonal.

What to look at: what remains is a suggestion of the word rather than the word.
The letters are still locatable — you can tell where the strokes were — but you
cannot read them cleanly. That is the frame that makes the case for the machine
existing at all.

## 10-swarm-orbit.png — letters on a circle

Each letter is placed on a circle and rotated to the curve's tangent, facing
outward.

What to look at: the letters are upright relative to the circle, not to the
sheet. Reading it means turning your head. This is also the frame where I found a
real bug: the first version rotated by `tangent + 90°`, which turned everything
sideways, because I was thinking of a glyph whose "up" is the +y axis. The
rasterised mask is already upright in image coordinates, so the tangent angle is
the whole correction. `MODEL.md` records it.

## 11-swarm-wave.png — letters riding a wave

The same placement along a sine curve, rotated to its tangent.

What to look at: the rotation tracks the slope. Letters on the rising part lean
one way, letters on the falling part lean the other, and at the crest and trough
they are level. The word "wave" is doing the describing.

## 12-swarm-spiral.png — the line printed twice

The same text placed twice along a spiral, with the copies accumulating into one
mask before being printed, so overlapping letters darken as they would on a press.

What to look at: where the two copies cross, the ink is darker. That is the
accumulation, not an artefact.

## 13-stack.png — a column that loses its nerve

Four lines, each printed at its own density: the first carries the full ink and
the last carries almost none (`--fade 0.75`). The lines are laid out with
`Font.render_block`-grade metrics, so the spacing comes from the font's real
ascent and descent rather than from a guessed pixel step.

What to look at: the gradient is smooth and monotone. Measured, the darkest
pixel of each successive line is about 0.08, 0.40 and 0.72 — the fade is real,
not a visual trick. The point of the frame is that a column of text can carry
an amount of information *about itself*: here, that it is losing something.

## 14-specimen.png — the machine that explains the library

Six tiles, the same word in each, one marking operation per tile: `paper`
(unmarked), `ink`, `ink + strike`, `ink + bleach`, `ink + bleed`, `colour`.
Each tile is captioned with the name of its operation.

What to look at: the difference between the `ink` tile and the `ink + strike`
tile is the difference between blending toward a colour and multiplying the
surface. For black ink those coincide, which is why the tiles look similar — and
the `colour` tile is where they finally diverge, because coloured ink moves the
surface toward the colour instead of toward black.

This frame is the closest thing the project has to documentation. If you read
only one image, read this one.

## 15-mono.png and 16-serif.png — the engine does not care

The same `press` machine with a monospace face and a serif face.

What to look at: nothing about the machine changed. The font is resolved by name,
its glyphs are rasterised with their real advances and real kerning, and the rest
of the pipeline is identical. Frame 15 in particular is a fair test: serif faces
have thin strokes and sharp terminals, which is exactly where a renderer that
snaps to a pixel grid would fall apart. Supersampling is why it does not.
