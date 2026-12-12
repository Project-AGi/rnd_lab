"""Tests for the type: glyph geometry, layout, rendering, transforms."""

import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from kloise.press import (
    Font,
    box_downsample,
    flip_mask,
    gradient_field,
    noise_field,
    paste,
    resize_mask,
    rotate_mask,
    shift_rows,
    shear_mask,
    stamp,
)


def have_font() -> bool:
    try:
        Font(size=24)
        return True
    except Exception:
        return False


class TestFontResolution(unittest.TestCase):
    def test_known_fonts_resolve(self):
        font = Font(name="dejavu", size=24)
        self.assertTrue(os.path.exists(font.path))
        self.assertGreater(font.ascent, 0)
        self.assertGreater(font.descent, 0)

    def test_explicit_path(self):
        font = Font(path="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size=24)
        self.assertGreater(font.ascent, 0)

    def test_missing_path_raises(self):
        with self.assertRaises(FileNotFoundError):
            Font(path="/no/such/font.ttf", size=24)

    def test_rejects_nonpositive_size(self):
        with self.assertRaises(ValueError):
            Font(size=0)

    def test_metrics_scale_with_size(self):
        small = Font(size=24)
        large = Font(size=96)
        self.assertGreater(large.ascent, small.ascent * 2)


class TestGlyphs(unittest.TestCase):
    @unittest.skipUnless(have_font(), "no usable font")
    def test_glyph_mask_is_normalised(self):
        font = Font(size=48)
        glyph = font.glyph("g")
        self.assertGreaterEqual(float(glyph.mask.min()), 0.0)
        self.assertLessEqual(float(glyph.mask.max()), 1.0)
        self.assertGreater(glyph.mask.size, 0)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_glyph_is_cached(self):
        font = Font(size=48)
        self.assertIs(font.glyph("g"), font.glyph("g"))

    @unittest.skipUnless(have_font(), "no usable font")
    def test_bearings_place_glyph_above_baseline(self):
        font = Font(size=48)
        for char in "Agq":
            glyph = font.glyph(char)
            # 'A' sits above the baseline; 'q' descends below it.
            self.assertLess(glyph.bearing_y, 1.0)
        self.assertGreater(font.glyph("q").bearing_y + font.glyph("q").height, font.ascent * 0.5)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_advances_are_positive_and_ordered(self):
        font = Font(size=48)
        self.assertGreater(font.glyph("i").advance, 0)
        self.assertGreater(font.glyph("W").advance, font.glyph("i").advance)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_space_has_no_ink(self):
        self.assertTrue(Font(size=48).glyph(" ").is_empty)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_kerning_is_finite(self):
        font = Font(size=48)
        value = font.kern("A", "V")
        self.assertTrue(np.isfinite(value))
        self.assertLess(value, font.size * 0.2)


class TestLayout(unittest.TestCase):
    @unittest.skipUnless(have_font(), "no usable font")
    def test_layout_positions_increase(self):
        font = Font(size=32)
        line = font.layout("abc")
        self.assertEqual(len(line), 3)
        self.assertEqual(line.text, "abc")
        xs = [p.x for p in line]
        self.assertEqual(xs, sorted(xs))

    @unittest.skipUnless(have_font(), "no usable font")
    def test_tracking_widens_the_line(self):
        font = Font(size=32)
        tight = font.advance_of("abc", tracking=0.0)
        loose = font.advance_of("abc", tracking=8.0)
        self.assertGreater(loose, tight)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_empty_text(self):
        font = Font(size=32)
        raster = font.render("")
        self.assertEqual(raster.text, "")
        self.assertEqual(raster.advance, 0.0)


class TestRender(unittest.TestCase):
    @unittest.skipUnless(have_font(), "no usable font")
    def test_render_has_ink_and_bounds(self):
        font = Font(size=48)
        raster = font.render("grace")
        self.assertGreater(raster.ink_coverage, 0.0)
        x0, y0, x1, y1 = raster.bbox()
        self.assertGreaterEqual(x0, 0)
        self.assertGreaterEqual(y0, 0)
        self.assertLessEqual(x1, raster.width)
        self.assertLessEqual(y1, raster.height)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_render_is_antialiased(self):
        font = Font(size=64)
        raster = font.render("oo")
        mask = raster.mask
        midtones = float(((mask > 0.05) & (mask < 0.95)).mean())
        self.assertGreater(midtones, 0.005)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_render_is_deterministic(self):
        font = Font(size=48)
        a = font.render("hello").mask
        b = font.render("hello").mask
        self.assertEqual(a.shape, b.shape)
        self.assertTrue(np.allclose(a, b))

    @unittest.skipUnless(have_font(), "no usable font")
    def test_larger_size_means_more_ink_area(self):
        small = Font(size=32).render("grace").mask
        large = Font(size=128).render("grace").mask
        self.assertGreater(float(large.sum()), float(small.sum()) * 4)

    @unittest.skipUnless(have_font(), "no usable font")
    def test_block_render_has_more_rows_than_line(self):
        font = Font(size=32)
        one = font.render("ab").mask.shape[0]
        block = font.render_block("ab\ncd").mask.shape[0]
        self.assertGreater(block, one)


class TestDownsample(unittest.TestCase):
    def test_box_downsample_averages(self):
        mask = np.zeros((4, 4), dtype=np.float32)
        mask[0:2, 0:2] = 1.0
        out = box_downsample(mask, 2)
        self.assertEqual(out.shape, (2, 2))
        self.assertAlmostEqual(float(out[0, 0]), 1.0)
        self.assertAlmostEqual(float(out[1, 1]), 0.0)

    def test_identity_for_factor_one(self):
        mask = np.random.default_rng(0).random((6, 6)).astype(np.float32)
        self.assertTrue(np.array_equal(box_downsample(mask, 1), mask))


class TestTransforms(unittest.TestCase):
    def test_rotate_preserves_mass(self):
        mask = np.zeros((16, 16), dtype=np.float32)
        mask[4:12, 4:12] = 1.0
        rotated = rotate_mask(mask, 30.0)
        self.assertGreater(rotated.size, 0)
        self.assertAlmostEqual(float(rotated.sum()), float(mask.sum()), delta=1.5)

    def test_rotate_zero_is_identity(self):
        mask = np.random.default_rng(1).random((12, 12)).astype(np.float32)
        self.assertTrue(np.allclose(rotate_mask(mask, 0.0), mask))

    def test_flip_reverses(self):
        mask = np.zeros((4, 4), dtype=np.float32)
        mask[0, :] = 1.0
        self.assertTrue(np.allclose(flip_mask(mask, vertical=True)[-1, :], 1.0))

    def test_shear_changes_shape(self):
        mask = np.ones((10, 10), dtype=np.float32)
        self.assertNotEqual(shear_mask(mask, 0.5).shape, (10, 10))

    def test_resize_target_height(self):
        mask = np.ones((20, 20), dtype=np.float32)
        self.assertEqual(resize_mask(mask, 8).shape[0], 8)

    def test_shift_rows_moves_each_row_by_its_own_offset(self):
        mask = np.zeros((4, 8), dtype=np.float32)
        mask[:, 0] = 1.0
        shifted = shift_rows(mask, [1, 2, 3, 4])
        for row, offset in enumerate([1, 2, 3, 4]):
            self.assertTrue(np.allclose(shifted[row, offset], 1.0), f"row {row}")
            self.assertTrue(np.allclose(shifted[row, 0], 0.0), f"row {row}")

    def test_stamp_clips_offsheet(self):
        canvas = np.zeros((8, 8), dtype=np.float32)
        stamp(canvas, np.ones((4, 4), dtype=np.float32), -2, -2)
        self.assertTrue(np.allclose(canvas[0:2, 0:2], 1.0))
        self.assertTrue(np.allclose(canvas[2:8, 2:8], 0.0))

    def test_stamp_accumulates(self):
        canvas = np.zeros((8, 8), dtype=np.float32)
        stamp(canvas, np.ones((4, 4), dtype=np.float32), 0, 0, gain=0.5)
        stamp(canvas, np.ones((4, 4), dtype=np.float32), 0, 0, gain=0.5)
        self.assertTrue(np.allclose(canvas[0:4, 0:4], 1.0))

    def test_paste_replaces(self):
        canvas = np.full((8, 8), 0.9, dtype=np.float32)
        paste(canvas, np.full((4, 4), 0.2, dtype=np.float32), 0, 0)
        self.assertTrue(np.allclose(canvas[0:4, 0:4], 0.2))
        self.assertTrue(np.allclose(canvas[4:8, 4:8], 0.9))


class TestFields(unittest.TestCase):
    def test_noise_field_is_normalised(self):
        rng = np.random.default_rng(3)
        field = noise_field(rng, (32, 32), 2.0)
        self.assertGreaterEqual(float(field.min()), 0.0)
        self.assertLessEqual(float(field.max()), 1.0)

    def test_noise_field_is_smoothed(self):
        rng = np.random.default_rng(3)
        field = noise_field(rng, (48, 48), 3.0)
        gradients = np.abs(np.diff(field, axis=1)).mean()
        white = rng.random((48, 48)).astype(np.float32)
        self.assertLess(gradients, float(np.abs(np.diff(white, axis=1)).mean()))

    def test_gradient_fields_endpoints(self):
        along_x = gradient_field((10, 10), "x")
        self.assertLess(float(along_x[0, 0]), float(along_x[0, -1]))
        along_y = gradient_field((10, 10), "y")
        self.assertLess(float(along_y[0, 0]), float(along_y[-1, 0]))
        radial = gradient_field((10, 10), "radial")
        # the corner is far from the centre, so it must be the larger value
        self.assertLess(float(radial[5, 5]), float(radial[0, 0]))
        self.assertGreaterEqual(float(radial.min()), 0.0)
        self.assertLessEqual(float(radial.max()), 1.0)


if __name__ == "__main__":
    unittest.main()
