"""The swift engine — deterministic boids.

This is the single source of truth for the physics. It is pure, seedable, and
has no I/O, so it can be unit-tested and driven headless. The web layer only
renders what this produces.

The model is Craig Reynolds' boids (1987) with three steering rules:

* separation — steer away from neighbours that get too close
* alignment  — steer toward the average heading of neighbours
* cohesion   — steer toward the centre of mass of neighbours

on top of a strong predator-avoidance force, a light wind, and soft bounds
that push a bird back when it drifts past the edge of the field.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


# --------------------------------------------------------------------------- #
# A tiny 2-D vector. Deliberately simple: no numpy dependency.
# --------------------------------------------------------------------------- #
class Vec2:
    __slots__ = ("x", "y")

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)

    # -- arithmetic ---------------------------------------------------------- #
    def __add__(self, o: "Vec2") -> "Vec2":
        return Vec2(self.x + o.x, self.y + o.y)

    def __sub__(self, o: "Vec2") -> "Vec2":
        return Vec2(self.x - o.x, self.y - o.y)

    def __neg__(self) -> "Vec2":
        return Vec2(-self.x, -self.y)

    def __mul__(self, s: float) -> "Vec2":
        return Vec2(self.x * s, self.y * s)

    def __truediv__(self, s: float) -> "Vec2":
        return Vec2(self.x / s, self.y / s)

    # -- geometry ----------------------------------------------------------- #
    def length(self) -> float:
        return math.hypot(self.x, self.y)

    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y

    def normalized(self) -> "Vec2":
        n = self.length()
        if n == 0.0:
            return Vec2(0.0, 0.0)
        return Vec2(self.x / n, self.y / n)

    def limited(self, max_len: float) -> "Vec2":
        n = self.length()
        if n <= max_len:
            return Vec2(self.x, self.y)
        return self * (max_len / n)

    def dot(self, o: "Vec2") -> float:
        return self.x * o.x + self.y * o.y

    def as_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Vec2({self.x:.3f}, {self.y:.3f})"


# --------------------------------------------------------------------------- #
# Tunable parameters. Everything the user can fiddle with lives here so the
# web control panel maps 1:1 onto these fields.
# --------------------------------------------------------------------------- #
@dataclass
class Params:
    count: int = 220            # number of birds
    perception: float = 55.0    # neighbour radius
    separation_radius: float = 22.0
    sep_weight: float = 1.6
    ali_weight: float = 1.0
    coh_weight: float = 0.9
    max_speed: float = 3.4
    min_speed: float = 1.6
    max_force: float = 0.09     # steering acceleration cap
    predator_avoid: float = 2.6  # how strongly birds flee the predator
    predator_radius: float = 95.0
    wind: float = 0.0           # constant horizontal nudge
    # field bounds (the "world"); the renderer maps this to the viewport
    world_w: float = 1000.0
    world_h: float = 620.0
    edge_margin: float = 60.0   # how far in from the edge the pull starts
    edge_weight: float = 0.12


@dataclass
class Bird:
    pos: Vec2
    vel: Vec2
    id: int = 0


# --------------------------------------------------------------------------- #
# The flock. Owns the birds, the spatial grid, and the step logic.
# --------------------------------------------------------------------------- #
class Flock:
    def __init__(self, params: Optional[Params] = None, seed: Optional[int] = None):
        self.params = params or Params()
        self.seed = seed
        self.birds: List[Bird] = []
        self.predator: Optional[Vec2] = None
        self._rng = None  # set by seed()
        self._rebuild()

    # -- setup -------------------------------------------------------------- #
    def _rebuild(self) -> None:
        p = self.params
        # Use a dedicated RNG so the *initial* layout is deterministic and
        # independent of anything else. Physics after step() is deterministic
        # because it is a pure function of state + params.
        import random
        rng = random.Random(self.seed)
        self._rng = rng
        self.birds = []
        for i in range(p.count):
            x = rng.uniform(0.0, p.world_w)
            y = rng.uniform(0.0, p.world_h)
            ang = rng.uniform(0.0, math.tau)
            sp = rng.uniform(p.min_speed, p.max_speed)
            vel = Vec2(math.cos(ang) * sp, math.sin(ang) * sp)
            self.birds.append(Bird(Vec2(x, y), vel, i))

    def reset(self, seed: Optional[int] = None) -> "Flock":
        if seed is not None:
            self.seed = seed
        self._rebuild()
        return self

    def set_predator(self, pos: Optional[Vec2]) -> None:
        self.predator = pos

    # -- spatial grid ------------------------------------------------------- #
    def _grid(self, cell: float) -> List[List[int]]:
        p = self.params
        cols = max(1, int(math.ceil(p.world_w / cell)))
        rows = max(1, int(math.ceil(p.world_h / cell)))
        grid: List[List[int]] = [[] for _ in range(cols * rows)]
        for i, b in enumerate(self.birds):
            cx = min(cols - 1, max(0, int(b.pos.x / cell)))
            cy = min(rows - 1, max(0, int(b.pos.y / cell)))
            grid[cy * cols + cx].append(i)
        return grid

    def _neighbors(self, idx: int, grid: List[List[int]], cell: float,
                   radius: float) -> List[int]:
        p = self.params
        cols = max(1, int(math.ceil(p.world_w / cell)))
        cx = int(self.birds[idx].pos.x / cell)
        cy = int(self.birds[idx].pos.y / cell)
        r2 = radius * radius
        out = []
        for gy in range(cy - 1, cy + 2):
            if gy < 0 or gy >= len(grid) // cols:
                continue
            for gx in range(cx - 1, cx + 2):
                if gx < 0 or gx >= cols:
                    continue
                for j in grid[gy * cols + gx]:
                    if j == idx:
                        continue
                    d = self.birds[idx].pos - self.birds[j].pos
                    if d.length_squared() <= r2:
                        out.append(j)
        return out

    # -- steering primitives ------------------------------------------------ #
    @staticmethod
    def _steer_toward(vel: Vec2, desired: Vec2, p: Params) -> Vec2:
        """Classic Reynolds steering: desired - velocity, capped at max_force."""
        desired = desired.limited(p.max_speed)
        steer = desired - vel
        return steer.limited(p.max_force)

    def _flock_forces(self, idx: int, grid: List[List[int]], cell: float) -> Vec2:
        p = self.params
        b = self.birds[idx]
        neighbors = self._neighbors(idx, grid, cell, p.perception)
        if not neighbors:
            return Vec2(0.0, 0.0)

        align = Vec2(0.0, 0.0)
        coh = Vec2(0.0, 0.0)
        sep = Vec2(0.0, 0.0)
        sep_n = 0
        for j in neighbors:
            o = self.birds[j]
            align = align + o.vel
            coh = coh + o.pos
            d = b.pos - o.pos
            d2 = d.length_squared()
            if d2 < p.separation_radius * p.separation_radius and d2 > 0:
                # weight by inverse distance so the closest push hardest
                sep = sep + d * (1.0 / math.sqrt(d2))
                sep_n += 1

        force = Vec2(0.0, 0.0)
        if align.length() > 0:
            force = force + self._steer_toward(b.vel, align.normalized(), p) * p.ali_weight
        if coh.length() > 0:
            center = coh * (1.0 / len(neighbors))
            to_center = (center - b.pos).normalized()
            force = force + self._steer_toward(b.vel, to_center, p) * p.coh_weight
        if sep_n > 0:
            sep = sep * (1.0 / sep_n)
            force = force + self._steer_toward(b.vel, sep.normalized(), p) * p.sep_weight
        return force

    def _predator_force(self, b: Bird) -> Vec2:
        if self.predator is None:
            return Vec2(0.0, 0.0)
        p = self.params
        d = b.pos - self.predator
        d2 = d.length_squared()
        r2 = p.predator_radius * p.predator_radius
        if d2 >= r2:
            return Vec2(0.0, 0.0)
        # Flee: direction away from predator, strength ramps up as it gets close.
        away = d.normalized()
        closeness = 1.0 - math.sqrt(d2) / p.predator_radius  # 0..1
        strength = p.predator_avoid * (0.4 + 0.6 * closeness)
        return away * strength

    def _edge_force(self, b: Bird) -> Vec2:
        p = self.params
        f = Vec2(0.0, 0.0)
        m = p.edge_margin
        # push back proportionally to how far past the margin the bird is
        if b.pos.x < m:
            f.x += (m - b.pos.x) / m
        elif b.pos.x > p.world_w - m:
            f.x -= (b.pos.x - (p.world_w - m)) / m
        if b.pos.y < m:
            f.y += (m - b.pos.y) / m
        elif b.pos.y > p.world_h - m:
            f.y -= (b.pos.y - (p.world_h - m)) / m
        return f * p.edge_weight

    # -- the step ----------------------------------------------------------- #
    def step(self) -> None:
        p = self.params
        cell = max(p.perception, p.separation_radius)
        grid = self._grid(cell)

        # compute all accelerations from the *current* state, then integrate
        # together — keeps the update symmetric and deterministic.
        acc = [Vec2(0.0, 0.0) for _ in range(len(self.birds))]
        for i, b in enumerate(self.birds):
            a = self._flock_forces(i, grid, cell)
            a = a + self._predator_force(b)
            a = a + self._edge_force(b)
            a.x += p.wind
            acc[i] = a

        for i, b in enumerate(self.birds):
            vel = b.vel + acc[i]
            # clamp speed between min and max (swifts don't hover)
            sp = vel.length()
            if sp > p.max_speed:
                vel = vel * (p.max_speed / sp)
            elif sp < p.min_speed and sp > 0:
                vel = vel * (p.min_speed / sp)
            b.vel = vel
            b.pos = b.pos + vel

    # -- convenience -------------------------------------------------------- #
    def snapshot(self) -> List[Tuple[float, float]]:
        return [b.pos.as_tuple() for b in self.birds]
