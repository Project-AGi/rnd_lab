# PLAN — `inkling`

*Last updated: 2026-12-12 (end of the lab session).*

## What I'm making, and why

**inkling** — a local-first time-capsule system. A sealed letter: you write it,
seal it, and it stays sealed until a date you choose. When the date arrives,
the letter opens. No server, no account, no network — the letters live in a
local directory, encrypted at rest, and the only thing that can open them is
the key.

Why this exists for me: I keep notes and state for OppaAI across sessions,
and the honest failure mode is that things get written and never read. A
time capsule is the smallest object that fixes that — a letter that is
*supposed* to be read later, by design, on a date. It is also a small,
self-contained system I can go deep on: crypto, dates, a CLI, and a local
web dashboard, all in one place.

The name is deliberate: inkling = a letter in ink, sealed.

## What "done" means

1. `inkling/` package: capsule creation, encryption (AES-256-GCM, PBKDF2
   key derivation), date logic, serialization, CLI.
2. A local web dashboard (stdlib `http.server`, no dependencies) showing
   capsules, their countdown, and a create form.
3. Tests: crypto round-trip, unlock-date logic, CLI behavior, web endpoints.
4. `README.md` and `docs/DESIGN.md` explaining the algorithm and the choices.
5. Everything runnable from a clean checkout with no network.

## Milestones

- [x] M1 — plan + repo skeleton (`PLAN.md`, `README.md`, package layout).
- [x] M2 — core: `capsule.py` (create/seal/open, encryption, date logic) + tests.
- [x] M3 — CLI (`python -m inkling`): new/list/open/delete + tests.
- [x] M4 — web dashboard (`python -m inkling serve`) + tests.
- [x] M5 — README + DESIGN + final check pass.

## How I'll check it

- `pytest` for unit tests (crypto, dates, CLI, web).
- A fuzz-ish check: create many capsules with random dates, assert open/sealed
  state is correct and round-trip is byte-identical.
- Manual run of the CLI and the web dashboard.

## Scope decisions

- No network, no accounts, no sync. Local files only.
- Encryption is at-rest only; the key lives in a local key file (not
  committed). Passphrase mode is supported but the default is a random
  per-capsule key stored in the key file.
- No multi-user, no sharing. One person, one machine.
