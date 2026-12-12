"""Unit tests for the swift engine.

Run directly:     python3 tests/test_core.py
Or under pytest:  python3 -m pytest tests/ -q
"""

import math
import os
import sys

# Make `import swift` work no matter where we run from.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest

from swift.core import Flock, Params, Vec2


def _mean_distance_to_centroid(flock):
    """Average distance of birds from the flock centroid — a convergence metric."""
    pts = flock.snapshot()
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return sum(math.hypot(p[0] - cx, p[1] - cy) for p in pts) / len(pts)


class TestConvergence(unittest.TestCase):
    def test_flock_converges_toward_centroid(self):
        p = Params(count=60, perception=80, sep_weight=1.2, coh_weight=1.2,
                   ali_weight=1.0, edge_weight=0.05, wind=0.0)
        flock = Flock(p, seed=7)
        before = _mean_distance_to_centroid(flock)
        for _ in range(120):
            flock.step()
        after = _mean_distance_to_centroid(flock)
        # Cohesion should tighten the flock, not scatter it.
        self.assertLess(after, before, "flock should converge, not disperse")

    def test_birds_never_stop(self):
        p = Params(count=40)
        flock = Flock(p, seed=1)
        for _ in range(50):
            flock.step()
        for b in flock.birds:
            self.assertGreater(b.vel.length(), 0.0, "a swift should never hover")


class TestPredator(unittest.TestCase):
    def test_birds_flee_the_predator(self):
        p = Params(count=60, predator_radius=120, predator_avoid=3.0,
                   edge_weight=0.02)
        flock = Flock(p, seed=3)
        # Park the predator at the centre and let the birds react.
        flock.set_predator(Vec2(p.world_w / 2, p.world_h / 2))
        for _ in range(40):
            flock.step()
        pts = flock.snapshot()
        cx = cy = p.world_w / 2
        dist = sum(math.hypot(x - cx, y - cy) for x, y in pts) / len(pts)
        self.assertGreater(dist, p.predator_radius * 0.5,
                           "birds should scatter away from the predator")


class TestBounds(unittest.TestCase):
    def test_birds_stay_in_bounds(self):
        p = Params(count=80, edge_weight=0.3, edge_margin=80)
        flock = Flock(p, seed=11)
        for _ in range(200):
            flock.step()
        margin = 60  # allow a little overshoot beyond the soft edge
        for x, y in flock.snapshot():
            self.assertGreaterEqual(x, -margin)
            self.assertLessEqual(x, p.world_w + margin)
            self.assertGreaterEqual(y, -margin)
            self.assertLessEqual(y, p.world_h + margin)


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_flock(self):
        a = Flock(Params(count=50), seed=42)
        b = Flock(Params(count=50), seed=42)
        for _ in range(60):
            a.step()
            b.step()
        self.assertEqual(a.snapshot(), b.snapshot(),
                         "same seed + steps must give the same flock")

    def test_different_seed_differs(self):
        a = Flock(Params(count=50), seed=1)
        b = Flock(Params(count=50), seed=2)
        for _ in range(30):
            a.step()
            b.step()
        self.assertNotEqual(a.snapshot(), b.snapshot())


class TestVec2(unittest.TestCase):
    def test_normalize_and_limit(self):
        v = Vec2(3, 4)
        self.assertAlmostEqual(v.length(), 5.0)
        n = v.normalized()
        self.assertAlmostEqual(n.length(), 1.0)
        self.assertEqual(Vec2(0, 0).normalized().as_tuple(), (0.0, 0.0))
        limited = Vec2(10, 0).limited(2.0)
        self.assertAlmostEqual(limited.length(), 2.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
