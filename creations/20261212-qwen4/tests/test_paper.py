"""Tests for the sheet: ink behaviour, determinism, measurement, io."""

import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kloise.paper import BLACK, Paper, load_surface, save_surface


class TestConstruction(unittest.TestCase):
    def test_shape_and_channels(self):
        grey = Paper(32, 16)
        self.assertEqual(grey.shape, (16, 32))
        self.assertEqual(grey.channels, 1)
        colour = Paper(32, 16, colour=True)
        self.assertEqual(colour.shape, (16, 32, 3))
        self.assertEqual(colour.channels, 3)

    def test_starts_at_tone(self):
        sheet = Paper(64, 64, tone=0.8, fiber=0.0)
        self.assertTrue(np.allclose(sheet.surface, 0.8))

    def test_fibre_is_reproducible(self):
        a = Paper(80, 60, fiber=0.05, seed=11).surface
        b = Paper(80, 60, fiber=0.05, seed=11).surface
        c = Paper(80, 60, fiber=0.05, seed=12).surface
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, c))

    def test_fibre_stays_in_range(self):
        sheet = Paper(64, 64, tone=0.5, fiber=0.3, seed=3)
        self.assertGreaterEqual(float(sheet.surface.min()), 0.0)
        self.assertLessEqual(float(sheet.surface.max()), 1.0)

    def test_rejects_bad_arguments(self):
        with self.assertRaises(ValueError):
            Paper(0, 10)
        with self.assertRaises(ValueError):
            Paper(10, 10, tone=1.4)
        with self.assertRaises(ValueError):
            Paper(10, 10, fiber=-0.1)

    def test_copy_is_independent(self):
        original = Paper(20, 20, seed=5)
        clone = original.copy()
        clone.ink(np.ones((20, 20), dtype=np.float32), density=0.9)
        self.assertLess(clone.mean(), original.mean())


class TestInk(unittest.TestCase):
    def setUp(self):
        self.sheet = Paper(40, 40, tone=0.95, fiber=0.0, seed=1)
        self.full = np.ones((40, 40), dtype=np.float32)

    def test_ink_darkens(self):
        self.sheet.ink(self.full, density=0.5)
        self.assertTrue(np.allclose(self.sheet.surface, 0.95 * 0.5))

    def test_ink_density_zero_is_noop(self):
        before = self.sheet.surface.copy()
        self.sheet.ink(self.full, density=0.0)
        self.assertTrue(np.array_equal(before, self.sheet.surface))

    def test_ink_of_black_reaches_black(self):
        self.sheet.ink(self.full, density=1.0)
        self.assertTrue(np.allclose(self.sheet.surface, BLACK))

    def test_strike_compounds_and_never_lightens(self):
        before = self.sheet.mean()
        self.sheet.strike(self.full, density=0.5)
        after = self.sheet.mean()
        self.assertLess(after, before)
        self.assertGreaterEqual(float(self.sheet.surface.min()), 0.0)
        self.sheet.strike(self.full, density=0.5)
        self.assertLess(self.sheet.mean(), after)

    def test_strike_matches_ink_for_black_ink(self):
        """Black ink is proportional, so the two operations coincide."""
        struck = self.sheet.copy()
        struck.strike(self.full, density=0.4)
        inked = self.sheet.copy()
        inked.ink(self.full, density=0.4)
        self.assertTrue(np.allclose(struck.surface, inked.surface, atol=1e-6))

    def test_ink_with_colour_diverges_from_strike(self):
        """Coloured ink moves toward the colour; a strike keeps darkening."""
        sheet = Paper(16, 16, tone=0.95, fiber=0.0, colour=True)
        full = np.full((16, 16), 1.0, dtype=np.float32)
        coloured = sheet.copy()
        coloured.ink(full, density=0.5, colour=(0.0, 0.0, 1.0))
        struck = sheet.copy()
        struck.strike(full, density=0.5)
        # the coloured coat carries more blue than the struck one
        self.assertGreater(float(coloured.surface[..., 2].mean()), float(struck.surface[..., 2].mean()))
        # and a strike leaves the channels equal, so no hue is introduced
        self.assertTrue(np.allclose(struck.surface[..., 0], struck.surface[..., 2], atol=1e-6))

    def test_strike_is_idempotent_in_shape(self):
        self.sheet.strike(self.full, density=0.3)
        self.assertEqual(self.sheet.shape, (40, 40))
        self.assertGreaterEqual(float(self.sheet.surface.min()), 0.0)

    def test_bleach_lightens(self):
        self.sheet.ink(self.full, density=0.8)
        inked = self.sheet.mean()
        self.sheet.bleach(self.full, amount=0.5)
        self.assertGreater(self.sheet.mean(), inked)

    def test_coloured_ink(self):
        sheet = Paper(16, 16, tone=1.0, fiber=0.0, colour=True, seed=2)
        sheet.ink(np.full((16, 16), 1.0, dtype=np.float32), density=1.0, colour=(0.2, 0.4, 0.8))
        self.assertTrue(np.allclose(sheet.surface[0, 0], [0.2, 0.4, 0.8], atol=1e-6))

    def test_mask_shape_mismatch_raises(self):
        with self.assertRaises(ValueError):
            self.sheet.ink(np.ones((10, 10), dtype=np.float32))

    def test_mask_is_clipped(self):
        self.sheet.ink(np.full((40, 40), 5.0, dtype=np.float32), density=1.0)
        self.assertTrue(np.allclose(self.sheet.surface, BLACK))


class TestPhysics(unittest.TestCase):
    def test_blur_spreads_and_conserves_mass(self):
        spike = np.zeros((48, 48), dtype=np.float32)
        spike[24, 24] = 1.0
        sheet = Paper.from_surface(spike, tone=0.0, fiber=0.0)
        before = float(sheet.surface.sum())
        sheet.blur(3.0)
        self.assertAlmostEqual(float(sheet.surface.sum()), before, delta=0.02)
        self.assertLess(float(sheet.surface.max()), 1.0)

    def test_dilate_thickens_and_erode_thins(self):
        # surface convention: 1.0 is paper, 0.0 is ink.
        surface = np.ones((40, 40), dtype=np.float32)
        surface[18:22, 18:22] = 0.0
        sheet = Paper.from_surface(surface, fiber=0.0)
        base = float(sheet.ink_coverage(threshold=0.5))
        sheet.dilate(2)
        grown = float(sheet.ink_coverage(threshold=0.5))
        sheet.erode(2)
        shrunk = float(sheet.ink_coverage(threshold=0.5))
        self.assertGreater(grown, base)
        self.assertLess(shrunk, grown)

    def test_vignette_darkens_edges(self):
        sheet = Paper(60, 60, tone=0.9, fiber=0.0, seed=4)
        centre = float(sheet.surface[30, 30])
        sheet.vignette(0.4)
        self.assertLess(float(sheet.surface[0, 0]), centre)

    def test_invert_is_an_involution(self):
        sheet = Paper(20, 20, tone=0.7, fiber=0.02, seed=6)
        before = sheet.surface.copy()
        sheet.invert().invert()
        self.assertTrue(np.allclose(before, sheet.surface, atol=1e-6))


class TestMeasurement(unittest.TestCase):
    def test_ink_coverage_counts_dark_pixels(self):
        sheet = Paper(20, 20, tone=1.0, fiber=0.0)
        sheet.ink(np.zeros((20, 20), dtype=np.float32), density=1.0)
        sheet.surface[0:5, :] = 0.1
        self.assertAlmostEqual(sheet.ink_coverage(threshold=0.5), 0.25)

    def test_is_blank(self):
        self.assertTrue(Paper(20, 20, tone=0.9, fiber=0.0).is_blank())
        sheet = Paper(20, 20, tone=0.9, fiber=0.0)
        sheet.ink(np.full((20, 20), 1.0, dtype=np.float32), density=0.9)
        self.assertFalse(sheet.is_blank())

    def test_contrast_spans_range(self):
        sheet = Paper(20, 20, tone=0.9, fiber=0.0)
        sheet.surface[0, 0] = 0.0
        sheet.surface[-1, -1] = 1.0
        self.assertAlmostEqual(sheet.contrast(), 1.0, places=5)


class TestIo(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        sheet = Paper(48, 32, tone=0.9, fiber=0.03, seed=8)
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "sheet.png")
            sheet.save(path)
            loaded = load_surface(path)
        self.assertEqual(loaded.shape, (32, 48))
        self.assertTrue(np.allclose(loaded, sheet.surface, atol=1.5 / 255.0))

    def test_save_colour_png(self):
        sheet = Paper(16, 16, colour=True, seed=1)
        sheet.ink(np.full((16, 16), 1.0, dtype=np.float32), 0.5, colour=(0.1, 0.2, 0.3))
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "c.png")
            sheet.save(path)
            loaded = load_surface(path)
        self.assertEqual(loaded.shape, (16, 16, 3))

    def test_from_surface_infers_channels(self):
        grey = np.full((8, 8), 0.5, dtype=np.float32)
        self.assertFalse(Paper.from_surface(grey).colour)
        rgb = np.full((8, 8, 3), 0.5, dtype=np.float32)
        self.assertTrue(Paper.from_surface(rgb).colour)

    def test_save_surface_helper(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "x.png")
            save_surface(np.full((4, 4), 0.25, dtype=np.float32), path)
            self.assertEqual(load_surface(path).shape, (4, 4))


if __name__ == "__main__":
    unittest.main()
