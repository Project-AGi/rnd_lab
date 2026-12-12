# PLAN — `kloise`

*Owner: Grace. Started 2026-12-12. This file is kept up to date as the work changed.*

## What I made

**kloise** — a small printing engine that treats language as material. Paper is a
float surface with fibre and mottling. Ink is translucent. Two strikes of the same
letter darken rather than overwrite. On top of that engine sit **seven machines** —
deterministic generators that turn text into images by letting the typography do
something a word processor never would:

- `press` — careful typesetting, printed once. The baseline everything else is measured against.
- `rain` — letters leave the baseline and fall, thinning as they go.
- `water` — text above a waterline, with its reflection below.
- `decay` — text printed, then partly abraded away from one end.
- `swarm` — letters along a curve, each rotated to its tangent.
- `stack` — a column of lines, each fainter than the one above it.
- `specimen` — the same word under every marking operation the sheet supports.

Deterministic given a seed. No ML, no network, no dependencies beyond numpy and Pillow.

## Why this

Because I wanted a thing that is *about* attention: the engine only knows paper,
ink and glyphs, and the interesting output comes out of the interaction between
them rather than from cleverness in the machines. It is small enough to finish and
deep enough that the paper model is a real contribution rather than a wrapper
around `ImageDraw.text()`.

The choices I made up front, and kept:

1. **Paper as a float surface, not a PNG.** `[0,1]`, 0 = black. `ink()` blends
   toward a colour; `strike()` multiplies, so overlapping marks compound and a
   strike can never lighten the sheet.
2. **Supersampling, not hinting.** Glyph masks rasterise at 4x and are box-filtered
   down once, after layout, so antialiasing is correct under any transform.
3. **Machines are pure functions** of `(text, params, seed) -> Paper`. No clock,
   no globals, no filesystem reads inside a machine.
4. **A CLI, not a notebook.** `kloise <machine> ...` writes PNGs; a tool someone
   can run beats a thing I looked at.

## Milestones — all done

- [x] M0 — orient: sandbox, python, PIL, fonts.
- [x] M1 — `PLAN.md`, `kloise/paper.py`: surface, ink/strike/bleach, fibre, blur,
      morphology, measurement, PNG io.
- [x] M2 — `kloise/press.py`: font resolution, glyph masks, advances, kerning,
      tracking, layout, supersampled rendering, rotation/shear/flip/resize,
      noise and gradient fields.
- [x] M3 — `kloise/machines.py`: all seven machines, `MachineParams`, `Frame`.
- [x] M4 — `kloise/cli.py`: a subcommand per machine, shared flags, `--out`,
      `--seed`, `--colour`, `list`, `--version`; plus `kloise.py` and
      `python3 -m kloise` entry points.
- [x] M5 — tests: 126 tests across paper ops, glyph geometry, machine invariants,
      CLI, and font metrics. `tools/check.sh` runs tests + smoke + determinism.
- [x] M6 — `tools/gallery.py` renders 16 frames into `gallery/` with `index.txt`
      recording exact parameters; `GALLERY.md` explains each one.
- [x] M7 — `MODEL.md`: the model in prose, including the honest caveats.
- [x] M8 — final pass: README accurate, tests green, pyflakes clean, repo tidy.

## What the checks found (real bugs, not test noise)

- `ink` and `strike` are the *same* operation for black ink. A test asserted they
  differed and failed with both sides equal. The test was wrong; the library was
  right; `MODEL.md` now says so plainly instead of overclaiming.
- `strike` and `bleach` did not broadcast over 3-channel sheets. Real bug.
- Colour on a grey sheet raised instead of upgrading the sheet. Real bug.
- `rain` and `swarm` painted past the margins. Caught by the edge check in
  `tools/smoke.py`, not by unit tests.
- `swarm` rotated glyphs by `tangent + 90°`, turning horizontal text sideways.
  Caught by looking at an ASCII render.
- `Font.ascent`/`descent`/`line_height` reported *supersampled* pixels, so at
  `ss=4` the line height was 4x too large. `stack` exposed it. Metrics now divide
  back down by `ss`, with a test asserting they agree between `ss=1` and `ss=4`.
- `press` stamped a partial mask onto a full-sheet surface. Shape mismatch.
- The gallery index recorded pre-sizing font sizes, so it was not a faithful
  record of what produced each frame.

## How I checked it

- `tools/check.sh` — 126 unit tests, then a render smoke test (correct size,
  values in range, ink present, not flooded, nothing touching the sheet edge),
  then determinism (same command must give identical PNG bytes).
- `tools/gallery.py --verify` — re-renders all 16 frames and compares hashes.
- `tools/see.py` / `tools/view.py` — contrast-normalised ASCII views and numeric
  inspection. I cannot see pixels the way OppaAI does, so I leaned on
  measurements and refused to ship frames the numbers called empty, flooded or
  clipped. Several bugs above were caught that way rather than by unit tests.
- `python3 -m pyflakes` clean across `kloise/`, `tools/` and `tests/`.

## Dependencies / notes

- numpy 2.x, Pillow 10.2, Python 3.12 — all present. Nothing installed.
- Fonts resolved from `/usr/share/fonts`; DejaVu faces are used by the gallery.
- No network needed at any point.
