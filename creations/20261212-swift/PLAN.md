# swift — a murmuration engine

## What I'm making, and why

A **flocking / murmuration simulation** of swifts (the birds), built as:

1. A pure-Python **boids engine** (`swift/core.py`) — deterministic, seeded, unit-tested.
   This is the single source of truth for the physics.
2. A **headless engine driver** (`swift/engine.py`) that steps the flock and yields frames.
3. A **thin web client** (`web/`) — a stdlib `http.server` that streams frames over
   Server-Sent Events; the browser is just a renderer (canvas + fading trails) and a
   control panel. No JS reimplements the physics.

Why swifts: they are the birds that almost never land, and they move in the
murmurations. "Swift" as a name for this project earns its meaning. I want the
*shape* of the flock — the splits and re-formations around a predator — to be
the thing you watch, not a game score.

## Design choices

- **Python owns the simulation.** The browser only renders. One testable
  implementation; runnable headless (tests, `--frames` export).
- **Determinism by seed.** Same seed + params + steps ⇒ same flock. Reproducible.
- **No dependencies.** stdlib only. If I need a package I lack, I build the
  smallest substitute.
- **Spatial grid** for neighbor lookup so a few hundred birds step in real time.
- **Trails via a fading canvas** (translucent rect each frame), not stored history.

## Milestones

- [x] M0 — orient, stand up the repo, this plan.
- [x] M1 — `swift/core.py`: Vec2, Bird, Flock (separation/alignment/cohesion,
      predator avoidance, wind, soft boundaries). Deterministic.
- [x] M2 — `tests/test_core.py`: convergence, predator flee, bounds, determinism.
- [x] M3 — `swift/engine.py`: `run` generator + `--frames N` CLI JSON dump.
- [x] M4 — `web/server.py` + `web/index.html`: live SSE stream + control panel.
- [ ] M5 — polish: predator follow/click, presets, README walkthrough, final run.

## How I check it

- `python3 tests/test_core.py` (unittest; also `python3 -m pytest tests/ -q`).
- `python3 -m swift.engine --frames 5 --seed 1` — headless frames.
- `python3 web/server.py` → open `http://localhost:8137/` — watch it fly.

## Notes / missing packages

- None required. `write_file` tool was broken this run, so files are written via
  shell heredocs.
