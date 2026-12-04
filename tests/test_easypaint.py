import os
import tempfile
import tkinter
import unittest

from easypaint import EasyPaint
from easypaint.easypaint import EasyPaintException


def _tk_available() -> bool:
    try:
        tkinter.Tk().destroy()
        return True
    except tkinter.TclError:
        return False


class _App(EasyPaint):
    def main(self) -> None:
        pass


@unittest.skipUnless(_tk_available(), 'no display available')
class EasyPaintTests(unittest.TestCase):
    def setUp(self):
        self.app = _App()

    def tearDown(self):
        self.app.close()

    def test_defaults(self):
        self.assertEqual(self.app.size, (500, 500))
        self.assertEqual(self.app.coordinates, (0, 0, 500, 500))

    def test_configure_size_resets_coordinates(self):
        self.app.easypaint_configure(size=(300, 200))
        self.assertEqual(self.app.size, (300, 200))
        self.assertEqual(self.app.coordinates, (0, 0, 300, 200))

    def test_configure_keeps_what_is_not_given(self):
        self.app.easypaint_configure(size=(300, 200), coordinates=(-1, -1, 1, 1), title='t', background='red')
        self.app.easypaint_configure(title='other')
        self.assertEqual(self.app.size, (300, 200))
        self.assertEqual(self.app.coordinates, (-1, -1, 1, 1))
        self.assertEqual(self.app.background, 'red')
        self.assertEqual(self.app.title, 'other')

    def test_configure_coordinates_only_keeps_size(self):
        self.app.easypaint_configure(size=(300, 200))
        self.app.easypaint_configure(coordinates=(-1, -1, 1, 1))
        self.assertEqual(self.app.size, (300, 200))

    def test_configure_is_atomic(self):
        self.app.easypaint_configure(size=(300, 200), coordinates=(0, 0, 3, 2), title='keep')
        item = self.app.create_line(0, 0, 1, 1)
        for kwargs in ({'size': (10, 10), 'coordinates': (1, 1, 1, 5)},
                       {'size': 'bad'},
                       {'size': (10, 10), 'background': 'not-a-color'},
                       {'coordinates': (0, 0, 1)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(EasyPaintException):
                self.app.easypaint_configure(title='changed', **kwargs)
            self.assertEqual(self.app.size, (300, 200))
            self.assertEqual(self.app.coordinates, (0, 0, 3, 2))
            self.assertEqual(self.app.title, 'keep')
            self.assertEqual(self.app.background, 'white')
            self.assertEqual(self.app._canvas.find_all(), (item,))

    def test_configure_geometry_erases_but_title_does_not(self):
        self.app.create_line(0, 0, 1, 1)
        self.app.easypaint_configure(title='x', background='black')
        self.assertEqual(len(self.app._canvas.find_all()), 1)
        self.app.easypaint_configure(size=(100, 100))
        self.assertEqual(len(self.app._canvas.find_all()), 0)

    def test_drawing_uses_float_pixels(self):
        self.app.easypaint_configure(size=(100, 100), coordinates=(0, 0, 10, 10))
        i = self.app.create_line(0, 0, 10, 10)
        self.assertEqual(self.app._canvas.coords(i), [0.0, 100.0, 100.0, 0.0])
        j = self.app.create_filled_circle(5, 5, 1)
        self.assertEqual(self.app._canvas.coords(j), [40.0, 40.0, 60.0, 60.0])

    def test_move(self):
        self.app.easypaint_configure(size=(100, 100), coordinates=(0, 0, 10, 10))
        i = self.app.create_line(0, 0, 1, 1)
        self.app.move(i, 1, 1)
        self.assertEqual(self.app._canvas.coords(i), [10.0, 90.0, 20.0, 80.0])

    def test_wrong_coordinates(self):
        with self.assertRaises(EasyPaintException):
            self.app.create_polygon(1, 2, 3)
        with self.assertRaises(EasyPaintException):
            self.app.create_line(0, 0, float('nan'), 1)
        with self.assertRaises(EasyPaintException):
            self.app.create_line(0, 0, 'a', 1)  # type: ignore[arg-type]

    def test_mouse_coordinates_are_inverse_of_drawing(self):
        self.app.easypaint_configure(size=(200, 100), coordinates=(-1, -1, 1, 1))
        received: list[tuple[int, float, float]] = []
        self.app.on_mouse_button = lambda b, x, y: received.append((b, x, y))  # type: ignore[method-assign]

        class Event:
            x, y, num = 150, 25, 1

        self.app._on_mouse_button(Event())  # type: ignore[arg-type]
        (_, x, y), = received
        self.assertEqual(self.app._viewport.to_pixels(x, y), (150, 25))

    def test_save_eps(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'a.eps')
            self.app.save_eps(path)
            self.assertTrue(os.path.getsize(path) > 0)
            with self.assertRaises(EasyPaintException):
                self.app.save_eps(os.path.join(d, 'missing', 'a.eps'))

    def test_closing(self):
        self.app.close()
        self.app.close()
        self.app.easypaint_configure(size=(10, 10))
        self.app.erase()
        self.app.title = 'x'
        with self.assertRaises(EasyPaintException):
            self.app.create_line(0, 0, 1, 1)


if __name__ == '__main__':
    unittest.main()
