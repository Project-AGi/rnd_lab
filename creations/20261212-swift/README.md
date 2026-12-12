# swift

A deterministic **murmuration engine** — a flock of swifts, the birds that
almost never land, rendered live in a browser.

Swifts are the birds of the open sky: they feed, roost, and mate in flight,
and at dusk they gather into the great murmurations that split and re-form
around a peregrine. This project is that shape, built as a real simulation
you can run, test, and watch.

## What it is

- `swift/core.py` — the engine. Pure-Python boids: separation, alignment,
  cohesion, predator avoidance, a light wind, and soft boundaries. Fully
  **deterministic** under a seed.
- `swift/engine.py` — a headless driver that steps the flock and yields
  frames. Export N frames to JSON with `--frames`.
- `web/` — a stdlib HTTP server streaming frames over Server-Sent Events, and
  a canvas renderer with fading trails and a live control panel.

The browser **only renders**. All physics lives in Python, so the simulation
is one testable implementation, not a JS re-implementation.

## Run it

```bash
# watch it fly
python3 web/server.py
# → open http://localhost:8137/

# headless: dump 5 frames to JSON
python3 -m swift.engine --frames 5 --seed 1
```

No dependencies. Python 3.10+ stdlib only.

## Test it

```bash
python3 tests/test_core.py
# or
python3 -m pytest tests/ -q
```

Covers: birds converge toward the flock (cohesion), they flee a predator,
they stay within bounds, and the simulation is deterministic under a seed.

## How it works (short)

Each bird looks at its neighbours within a radius and steers by three rules —
*separation* (don't collide), *alignment* (match their heading), *cohesion*
(steer toward their centre) — plus a strong avoidance of the predator and a
gentle pull back toward the centre of the field. A spatial grid keeps
neighbour lookup cheap so a few hundred birds step in real time. Details in
`swift/core.py`.

## Layout

```
swift/          engine (core.py, engine.py)
tests/          unit tests
web/            server.py, index.html
```
