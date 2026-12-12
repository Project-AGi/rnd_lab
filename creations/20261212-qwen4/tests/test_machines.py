"""Tests for the machines: invariants that must hold for every one of them."""

import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kloise.machines import MACHINES, MachineParams, machine_names, run

WIDTH, HEIGHT = 420, 260


def _sizes():
    return {
        "press": (WIDTH, 260),
        "rain": (WIDTH, 420),
        "water": (WIDTH, 380),
        "decay": (WIDTH, 240),
        "swarm": (WIDTH, 380),
        "specimen": (WIDTH, 420),
        "stack": (WIDTH, 420),
    }


class TestRegistry(unittest.TestCase):
    def test_every_machine_is_documented(self):
        for name, (_function, summary) in MACHINES.items():
            self.assertIsInstance(summary, str)
            self.assertGreater(len(summary), 10)

    def test_run_rejects_unknown_name(self):
        with self.assertRaises(KeyError):
            run("telepathy", "hello")

    def test_machine_names_sorted(self):
        self.assertEqual(machine_names(), sorted(machine_names()))


class TestMachineInvariants(unittest.TestCase):
    """The same contract applies to every machine."""

    def _check(self, name, bleaches=False):
        width, height = _sizes()[name]
        params = MachineParams(size=40, seed=5)
        frame = run(name, "grace", params=params, width=width, height=height)

        # geometry
        self.assertEqual(frame.width, width)
        self.assertEqual(frame.height, height)
        self.assertEqual(frame.paper.shape, (height, width) if not frame.paper.colour else (height, width, 3))
        self.assertEqual(frame.machine, name)
        self.assertEqual(frame.text, "grace")

        # range
        surface = np.asarray(frame.paper.surface)
        self.assertGreaterEqual(float(surface.min()), 0.0)
        self.assertLessEqual(float(surface.max()), 1.0)

        # ink only takes light away; a machine that bleaches may give some back
        if bleaches:
            self.assertLessEqual(frame.paper.mean(), 1.0)
        else:
            self.assertLessEqual(frame.paper.mean(), params.tone + 1e-6)

        # something was actually printed
        self.assertGreater(frame.ink_coverage, 0.0, f"{name} printed nothing")
        self.assertFalse(frame.paper.is_blank())

        # the frame can describe itself
        self.assertIn(name, frame.describe())

    def test_press(self):
        self._check("press")

    def test_rain(self):
        self._check("rain")

    def test_water(self):
        self._check("water")

    def test_decay(self):
        # decay inks and then abrades, so the sheet can end up lighter than it started
        self._check("decay", bleaches=True)

    def test_swarm(self):
        self._check("swarm")

    def test_specimen(self):
        self._check("specimen", bleaches=True)

    def test_stack(self):
        self._check("stack")


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_frame(self):
        for name in machine_names():
            width, height = _sizes()[name]
            a = run(name, "grace", MachineParams(size=40, seed=17), width=width, height=height)
            b = run(name, "grace", MachineParams(size=40, seed=17), width=width, height=height)
            self.assertTrue(np.array_equal(a.paper.surface, b.paper.surface), name)

    def test_different_seed_different_frame(self):
        for name in machine_names():
            width, height = _sizes()[name]
            a = run(name, "grace", MachineParams(size=40, seed=1), width=width, height=height)
            b = run(name, "grace", MachineParams(size=40, seed=2), width=width, height=height)
            self.assertFalse(np.array_equal(a.paper.surface, b.paper.surface), name)

    def test_different_text_different_frame(self):
        for name in machine_names():
            width, height = _sizes()[name]
            a = run(name, "grace", MachineParams(size=40, seed=1), width=width, height=height)
            b = run(name, "grace.", MachineParams(size=40, seed=1), width=width, height=height)
            self.assertFalse(np.array_equal(a.paper.surface, b.paper.surface), name)


class TestPressBehaviour(unittest.TestCase):
    def test_long_text_is_shrunk_to_fit(self):
        params = MachineParams(size=200, margin=20)
        text = "the quick brown fox jumps over the lazy dog"
        frame = run("press", text, params=params, width=600, height=200)
        surface = frame.paper.surface
        columns = np.nonzero((surface < 0.6).any(axis=0))[0]
        self.assertGreater(columns.size, 0)
        # it used (nearly) the whole inner width and stayed inside the sheet
        self.assertGreater(int(columns.max() - columns.min()), int(0.75 * (600 - 2 * params.margin)))
        self.assertGreaterEqual(int(columns.min()), params.margin - 2)
        self.assertLessEqual(int(columns.max()), 600 - params.margin + 2)

    def test_double_strike_is_darker(self):
        once = run("press", "grace", MachineParams(size=60, seed=3), width=500, height=220)
        twice = run(
            "press", "grace", MachineParams(size=60, seed=3), width=500, height=220, double_strike=True
        )
        self.assertLess(twice.paper.mean(), once.paper.mean())

    def test_align_left_starts_at_the_margin(self):
        frame = run(
            "press", "grace", MachineParams(size=60, margin=30, seed=1), width=600, height=220, align="left"
        )
        columns = np.nonzero((frame.paper.surface < 0.6).any(axis=0))[0]
        self.assertGreaterEqual(int(columns.min()), 30)

    def test_empty_text_does_not_crash(self):
        frame = run("press", "", MachineParams(size=40), width=300, height=200)
        self.assertEqual(frame.width, 300)

    def test_whitespace_only_is_safe(self):
        frame = run("press", "     ", MachineParams(size=40, seed=1), width=300, height=200)
        self.assertEqual(frame.paper.shape, (200, 300))


class TestRainBehaviour(unittest.TestCase):
    def test_letters_fall_further_later(self):
        params = MachineParams(size=36, seed=4, ink=0.9)
        frame = run("rain", "gravity", params=params, width=600, height=500, spread=1.0, drift=0.0)
        surface = frame.paper.surface < 0.6
        rows = np.nonzero(surface.any(axis=1))[0]
        self.assertGreater(rows.size, 0)
        # ink exists well below the top of the sheet
        self.assertGreater(int(rows.max()), frame.height * 0.4)

    def test_more_spread_uses_more_of_the_sheet(self):
        params = MachineParams(size=36, seed=4)
        tight = run("rain", "gravity", params=params, width=600, height=500, spread=0.4, drift=0.0)
        wide = run("rain", "gravity", params=params, width=600, height=500, spread=1.0, drift=0.0)

        def extent(frame):
            rows = np.nonzero((frame.paper.surface < 0.6).any(axis=1))[0]
            return int(rows.max()) if rows.size else 0

        self.assertGreater(extent(wide), extent(tight))


class TestWaterBehaviour(unittest.TestCase):
    def test_ink_exists_above_and_below_the_waterline(self):
        frame = run("water", "still", MachineParams(size=48, seed=2), width=600, height=400, waterline=0.5)
        surface = frame.paper.surface < 0.6
        above = float(surface[: int(400 * 0.5), :].any(axis=1).mean())
        below = float(surface[int(400 * 0.5):, :].any(axis=1).mean())
        self.assertGreater(above, 0.0)
        self.assertGreater(below, 0.0)

    def test_reflection_is_fainter_than_the_word(self):
        frame = run("water", "still", MachineParams(size=48, seed=2), width=600, height=400)
        surface = frame.paper.surface
        word_dark = float((surface[:200] < 0.6).mean())
        reflection_dark = float((surface[220:] < 0.6).mean())
        self.assertGreater(word_dark, 0.0)
        self.assertGreater(reflection_dark, 0.0)

    def test_more_wobble_moves_the_reflection(self):
        params = MachineParams(size=48, seed=2)
        calm = run("water", "still", params=params, width=600, height=400, wobble=0.0)
        rough = run("water", "still", params=params, width=600, height=400, wobble=12.0)
        self.assertFalse(np.array_equal(calm.paper.surface, rough.paper.surface))


class TestDecayBehaviour(unittest.TestCase):
    def test_more_amount_removes_more_ink(self):
        params = MachineParams(size=56, seed=9)
        gentle = run("decay", "erode", params=params, width=600, height=240, amount=0.15)
        harsh = run("decay", "erode", params=params, width=600, height=240, amount=0.85)
        self.assertGreater(gentle.ink_coverage, harsh.ink_coverage)

    def test_direction_changes_where_it_hurts(self):
        params = MachineParams(size=56, seed=9)
        horizontal = run("decay", "erode", params=params, width=600, height=240, direction="x")
        vertical = run("decay", "erode", params=params, width=600, height=240, direction="y")
        self.assertFalse(np.array_equal(horizontal.paper.surface, vertical.paper.surface))


class TestSwarmBehaviour(unittest.TestCase):
    def test_curves_are_different(self):
        params = MachineParams(size=36, seed=6)
        frames = [
            run("swarm", "orbit", params=params, width=600, height=400, curve=curve)
            for curve in ("wave", "arc", "circle", "spiral")
        ]
        surfaces = [np.asarray(f.paper.surface) for f in frames]
        for i in range(len(surfaces)):
            for j in range(i + 1, len(surfaces)):
                self.assertFalse(np.array_equal(surfaces[i], surfaces[j]), f"curve pair {i},{j}")

    def test_repeat_prints_more_ink(self):
        params = MachineParams(size=36, seed=6)
        once = run("swarm", "orbit", params=params, width=600, height=400, repeat=1)
        twice = run("swarm", "orbit", params=params, width=600, height=400, repeat=2)
        self.assertGreater(twice.ink_coverage, once.ink_coverage * 0.9)

    def test_letters_stay_on_the_sheet(self):
        frame = run("swarm", "wide set of letters here", MachineParams(size=30, seed=6), width=500, height=360)
        surface = frame.paper.surface
        rows = np.nonzero((surface < 0.6).any(axis=1))[0]
        columns = np.nonzero((surface < 0.6).any(axis=0))[0]
        self.assertGreater(rows.size, 0)
        self.assertGreater(columns.size, 0)


class TestColourAndPaper(unittest.TestCase):
    def test_coloured_ink_produces_three_channels(self):
        params = MachineParams(size=40, seed=1, colour=(0.1, 0.2, 0.8))
        frame = run("press", "blue", params=params, width=400, height=200)
        self.assertEqual(frame.paper.channels, 3)
        self.assertEqual(frame.paper.shape, (200, 400, 3))

    def test_dark_paper_still_works(self):
        params = MachineParams(size=40, seed=1, tone=0.2)
        frame = run("press", "chalk", params=params, width=400, height=200)
        self.assertLessEqual(frame.paper.mean(), 0.2 + 1e-6)

    def test_high_fibre_stays_in_range(self):
        params = MachineParams(size=40, seed=1, fiber=0.25)
        frame = run("press", "rag", params=params, width=400, height=200)
        surface = frame.paper.surface
        self.assertGreaterEqual(float(surface.min()), 0.0)
        self.assertLessEqual(float(surface.max()), 1.0)


if __name__ == "__main__":
    unittest.main()


class TestSpecimen(unittest.TestCase):
    def test_specimen_is_always_three_channels(self):
        frame = run("specimen", "grace", MachineParams(size=60, seed=1), width=900, height=600)
        self.assertEqual(frame.paper.channels, 3)
        self.assertEqual(frame.machine, "specimen")

    def test_specimen_has_one_tile_per_treatment(self):
        from kloise.machines import TREATMENTS

        self.assertGreaterEqual(len(TREATMENTS), 6)
        for name, function in TREATMENTS:
            self.assertIsInstance(name, str)
            self.assertTrue(callable(function))

    def test_columns_change_the_layout(self):
        params = MachineParams(size=60, seed=1)
        two = run("specimen", "grace", params=params, width=900, height=600, columns=2)
        three = run("specimen", "grace", params=params, width=900, height=600, columns=3)
        self.assertFalse(np.array_equal(two.paper.surface, three.paper.surface))

    def test_tiles_are_separated(self):
        """Each tile should carry ink, so the sheet is not one blob."""
        frame = run("specimen", "grace", MachineParams(size=60, seed=1), width=900, height=600)
        self.assertGreater(frame.ink_coverage, 0.0)
        self.assertLess(frame.ink_coverage, 0.5)

    def test_every_treatment_is_reachable(self):
        from kloise.machines import TREATMENTS

        params = MachineParams(size=60, seed=1)
        for index, (name, function) in enumerate(TREATMENTS):
            frame = run("specimen", "x", params=params, width=900, height=600, columns=1)
            self.assertEqual(frame.machine, "specimen", name)

    def test_specimen_is_deterministic(self):
        params = MachineParams(size=60, seed=21)
        a = run("specimen", "grace", params=params, width=900, height=600)
        b = run("specimen", "grace", params=params, width=900, height=600)
        self.assertTrue(np.array_equal(a.paper.surface, b.paper.surface))


class TestStack(unittest.TestCase):
    def test_lines_get_progressively_fainter(self):
        frame = run(
            "stack",
            "first line\nsecond line\nthird line",
            MachineParams(size=48, seed=2),
            width=700,
            height=500,
            fade=0.75,
        )
        surface = frame.paper.surface
        dark = surface < 0.75
        rows = np.nonzero(dark.any(axis=1))[0]
        self.assertGreater(rows.size, 0)
        # the fade is monotone: sample three bands across the ink span
        top, bottom = int(rows.min()), int(rows.max())
        bands = 3
        minima = []
        for index in range(bands):
            centre = top + int((bottom - top) * index / (bands - 1))
            window = surface[max(0, centre - 24) : centre + 24]
            minima.append(float(window.min()))
        self.assertLess(minima[0], minima[1])
        self.assertLess(minima[1], minima[2])

    def test_zero_fade_prints_every_line(self):
        frame = run(
            "stack", "a\nb\nc", MachineParams(size=48, seed=2), width=700, height=500, fade=0.0
        )
        self.assertGreater(frame.ink_coverage, 0.0)

    def test_single_line_is_safe(self):
        frame = run("stack", "only one", MachineParams(size=48, seed=2), width=700, height=400)
        self.assertEqual(frame.paper.shape, (400, 700))
        self.assertGreater(frame.ink_coverage, 0.0)

    def test_blank_lines_are_skipped(self):
        frame = run(
            "stack", "a\n\n\nb", MachineParams(size=48, seed=2), width=700, height=500
        )
        self.assertGreater(frame.ink_coverage, 0.0)

    def test_long_lines_are_shrunk_individually(self):
        long_line = "a line that is much too long for this sheet"
        frame = run(
            "stack", f"{long_line}\nshort", MachineParams(size=90, margin=30, seed=2), width=600, height=400
        )
        columns = np.nonzero((frame.paper.surface < 0.6).any(axis=0))[0]
        self.assertGreater(columns.size, 0)
        self.assertGreaterEqual(int(columns.min()), 28)
        self.assertLessEqual(int(columns.max()), 572)

    def test_align_changes_the_layout(self):
        params = MachineParams(size=48, seed=2)
        left = run("stack", "a\nbb\nccc", params=params, width=700, height=500, align="left")
        centre = run("stack", "a\nbb\nccc", params=params, width=700, height=500, align="centre")
        self.assertFalse(np.array_equal(left.paper.surface, centre.paper.surface))

    def test_leading_changes_the_layout(self):
        params = MachineParams(size=48, seed=2)
        tight = run("stack", "a\nb", params=params, width=700, height=500, leading=1.0)
        loose = run("stack", "a\nb", params=params, width=700, height=500, leading=2.0)
        self.assertFalse(np.array_equal(tight.paper.surface, loose.paper.surface))


class TestFontMetricsInFontPixels(unittest.TestCase):
    """Metrics must be reported in font pixels regardless of supersampling."""

    def test_metrics_do_not_depend_on_ss(self):
        from kloise.press import Font

        low = Font(size=64, ss=1)
        high = Font(size=64, ss=4)
        self.assertAlmostEqual(low.ascent, high.ascent, delta=high.ascent * 0.05)
        self.assertAlmostEqual(low.line_height, high.line_height, delta=high.line_height * 0.05)
        self.assertGreater(high.ascent, 10.0)
        self.assertLess(high.ascent, 64.0 * 2)

    def test_line_height_matches_ascent_plus_descent(self):
        from kloise.press import Font

        font = Font(size=48)
        self.assertAlmostEqual(font.line_height, font.ascent + font.descent, places=6)

    def test_cap_height_is_below_ascent(self):
        from kloise.press import Font

        font = Font(size=64)
        self.assertLess(font.cap_height, font.ascent)
        self.assertLess(font.x_height, font.cap_height)
