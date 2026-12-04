import math
import unittest

from easypaint.easypaint import Viewport

SCREEN = (1000, 800)


class ResolveTests(unittest.TestCase):
    def test_default_coordinates_are_size(self):
        vp = Viewport.resolve((400, 300), None, SCREEN)
        self.assertEqual(vp.size, (400, 300))
        self.assertEqual(vp.coordinates, (0, 0, 400, 300))
        self.assertEqual(vp.scale, (1, 1))

    def test_full(self):
        vp = Viewport.resolve('full', None, SCREEN)
        self.assertEqual(vp.size, SCREEN)
        self.assertEqual(vp.coordinates, (0, 0, 1000, 800))

    def test_fit_without_coordinates_is_full(self):
        self.assertEqual(Viewport.resolve('FIT', None, SCREEN).size, SCREEN)

    def test_fit_keeps_aspect_ratio(self):
        vp = Viewport.resolve('FIT', (-1, -1, 1, 1), SCREEN)
        self.assertEqual(vp.size, (800, 800))
        sx, sy = vp.scale
        self.assertAlmostEqual(sx, sy)

        vp = Viewport.resolve('FIT', (0, 0, 100, 10), SCREEN)
        self.assertEqual(vp.size, (1000, 100))
        sx, sy = vp.scale
        self.assertAlmostEqual(sx, sy)

    def test_fit_with_inverted_axes(self):
        vp = Viewport.resolve('FIT', (0, 10, 100, 0), SCREEN)
        self.assertEqual(vp.size, (1000, 100))

    def test_size_bigger_than_screen_is_reduced(self):
        vp = Viewport.resolve((2000, 400), (0, 0, 2000, 400), SCREEN)
        self.assertEqual(vp.size, (1000, 400))
        self.assertEqual(vp.scale, (0.5, 1))
        self.assertEqual(vp.to_pixels(2000, 0), (1000, 400))

    def test_invalid_size(self):
        for size in ('BIG', (0, 10), (10, -1), (10,), (1.5, 2), (True, 2), 5, (1, 2, 3)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                Viewport.resolve(size, None, SCREEN)

    def test_invalid_coordinates(self):
        bad = [(0, 0, 0, 10), (0, 5, 10, 5), (0, 0, 1), (0, 0, math.nan, 1),
               (0, 0, math.inf, 1), 'abc', (0, 0, 1, '2'), (0, 0, 1, True)]
        for coordinates in bad:
            with self.subTest(coordinates=coordinates), self.assertRaises(ValueError):
                Viewport.resolve((100, 100), coordinates, SCREEN)


class TransformTests(unittest.TestCase):
    def test_edges_map_to_canvas_edges(self):
        vp = Viewport(600, 400, -1.0, -2.0, 1.0, 2.0)
        self.assertEqual(vp.to_pixels(-1, 2), (0, 0))        # left, top
        self.assertEqual(vp.to_pixels(1, -2), (600, 400))    # right, bottom
        self.assertEqual(vp.to_pixels(0, 0), (300, 200))
        self.assertEqual(vp.center, (0, 0))

    def test_inverted_y_axis(self):
        vp = Viewport(400, 300, 0.0, 300.0, 400.0, 0.0)
        self.assertEqual(vp.to_pixels(0, 0), (0, 0))
        self.assertEqual(vp.to_pixels(400, 300), (400, 300))
        self.assertEqual(vp.scale, (1, 1))

    def test_inverted_x_axis(self):
        vp = Viewport(100, 100, 10.0, 0.0, 0.0, 10.0)
        self.assertEqual(vp.to_pixels(10, 10), (0, 0))
        self.assertEqual(vp.to_pixels(0, 0), (100, 100))

    def test_roundtrip(self):
        for coords in [(-1.0, -1.0, 1.0, 1.0), (0.0, 300.0, 400.0, 0.0), (5.5, 2.0, -3.5, 9.0)]:
            vp = Viewport(640, 480, *coords)
            for px, py in [(0, 0), (1, 1), (320, 240), (639, 479), (640, 480)]:
                x, y = vp.to_user(px, py)
                bx, by = vp.to_pixels(x, y)
                self.assertAlmostEqual(bx, px)
                self.assertAlmostEqual(by, py)

    def test_flat(self):
        vp = Viewport(100, 100, 0.0, 0.0, 10.0, 10.0)
        self.assertEqual(vp.to_pixels_flat([0, 0, 10, 10, 5, 5]), [0, 100, 100, 0, 50, 50])
        with self.assertRaises(ValueError):
            vp.to_pixels_flat([1, 2, 3])
        with self.assertRaises(ValueError):
            vp.to_pixels_flat([1, math.nan])
        with self.assertRaises(ValueError):
            vp.to_pixels_flat([1, 'a'])  # type: ignore[list-item]

    def test_delta(self):
        vp = Viewport(200, 100, 0.0, 0.0, 10.0, 10.0)
        self.assertEqual(vp.delta_to_pixels(1, 1), (20, -10))
        inv = Viewport(200, 100, 0.0, 10.0, 10.0, 0.0)
        self.assertEqual(inv.delta_to_pixels(1, 1), (20, 10))

    def test_degenerate_viewport_rejected(self):
        with self.assertRaises(ValueError):
            Viewport(100, 100, 1.0, 0.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            Viewport(0, 100, 0.0, 0.0, 1.0, 1.0)


if __name__ == '__main__':
    unittest.main()
