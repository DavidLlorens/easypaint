"""
2026/12/04 - 2.0.0 - Nuevo modelo de coordenadas continuo: (left, bottom, right, top) son los BORDES
                      del lienzo. Las coordenadas por defecto son (0, 0, width, height) y la escala
                      es width / (right - left). Migración desde 1.x: (0, 0, w-1, h-1) -> (0, 0, w, h)
                      y size=(w+1, h+1) con coordinates=(0, 0, w, h) -> size=(w, h).
                    - Las propiedades 'size' y 'coordinates' son de solo lectura; se cambian con
                      easypaint_configure(...), que ahora es atómico (si falla no cambia nada).
                    - easypaint_configure(...): todos los parámetros son opcionales. 'None' significa
                      "no cambiar" (antes se reiniciaban título y fondo).
                    - Valida 'size' y 'coordinates' (NaN, inf, tipos, mayúsculas/minúsculas en 'FIT'/'FULL').
                    - Un tamaño mayor que la pantalla se reduce de verdad (antes se recortaba el widget).
                    - 'FIT' conserva exactamente la proporción de las coordenadas.
                    - Se pasan coordenadas decimales a Tk (antes se truncaban con int()).
                    - create_point dibuja un punto de 2x2 píxeles centrado en (x, y).
                    - save_eps lanza EasyPaintException si falla (antes devolvía 0/1).
                    - close() hace quit() antes de destroy(); run() no lanza el mainloop si se cerró en main().
                    - Las excepciones conservan la causa original (raise ... from).
2026/10/15 - 1.0.11 - Quitadas dos dependencias innecesarias.
2026/09/04 - 1.0.10 - Cambia 'tkinter.Event[tkinter.Canvas]' por 'tkinter.Event' en los métodos 
                      on_mouse_release, on_mouse_button y on_mouse_motion para evitar errores 
                      de tipado en Python 3.12.
2026/06/08 - 1.0.9 - Añade `py.typed` al paquete para publicar tipos correctamente en PyPI.
                   - Ajusta el empaquetado para eliminar el aviso de stub ausente.
2026/06/06 - 1.0.8 - Añade tipado compatible con Python 3.12 y actualiza metadatos de versión.
                   - Ajusta la API pública del módulo con anotaciones explícitas.
2024/09/30 - 1.0.7 - Corregido bug cuando self.coordinates es None.
2024/09/27 - 1.0.6 - Corregido __slots__ y tipo del método after.
                   - Added 'TVERSION' constant
                   - Corrige bug en 'FIT' (ver 1.0.5).
2023/09/21 - 1.0.5 - Added 'VERSION' constant
                   - easypaint_configure(...): Parameter 'size' now has three options:
                        'FIT'   : max available size keaping aspect ratio (see param 'coordinates')
                        'FULL'  : max available size
                        (width, height)
2022/09/22 - 1.0.4 - Corregido create_filled_polygon(...)
2022/09/22 - 1.0.3 - Añade create_filled_polygon(...)
2022/09/22 - 1.0.2 - Añade create_polygon(...)
2022/09/01 - 1.0.1 - Biblioteca para crear ventanas con un lienzo.

@author: David Llorens
@contact: dllorens@uji.es
@copyright: Universitat Jaume I de Castelló (2024)
@licence: GNU Affero General Public License v3
"""

import math
import tkinter
from abc import ABC, abstractmethod
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Any, Callable, Protocol, Sequence, cast

TVERSION = (2, 0, 0)
VERSION = '.'.join([str(e) for e in TVERSION])

DEFAULT_CANVAS_WIDTH = 500
DEFAULT_CANVAS_HEIGHT = 500
WINDOW_DECORATION_HEIGHT = 70  # barra de menús, barra de título y márgenes del sistema
WINDOW_TITLE_BAR = 32  # alto estimado de la barra de título
WINDOW_MARGIN = 12  # espacio libre bajo la ventana al recolocarla


# --- Geometría del lienzo (sin tkinter) --------------------------------------------------------
#
# Modelo: coordinates = (left, bottom, right, top) son los BORDES del lienzo.
# Un punto de usuario (x, y) se dibuja en el píxel:
#
#     px = (x - left) * width  / (right - left)
#     py = (top - y)  * height / (top - bottom)
#
# Así, left/top están en el píxel 0 y right/bottom en el píxel width/height.
# Los ejes invertidos (right < left o top < bottom) no necesitan tratamiento especial.

Coordinates = tuple[float, float, float, float]

SIZE_ERROR = "Parameter 'size' must be a tuple of two integers greater than 0, 'FIT' or 'FULL'"
COORDINATES_ERROR = "Parameter 'coordinates' must be a tuple of four finite numbers (left, bottom, right, top)"


def _is_number(value: object) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(float(value))


def _is_positive_int(value: object) -> bool:
    return isinstance(value, Integral) and not isinstance(value, bool) and int(value) > 0


def check_size(size: object) -> tuple[int, int]:
    if isinstance(size, (tuple, list)) and len(size) == 2:
        width, height = size
        if _is_positive_int(width) and _is_positive_int(height):
            return int(width), int(height)
    raise ValueError(SIZE_ERROR)


def check_coordinates(coordinates: object) -> Coordinates:
    if isinstance(coordinates, (tuple, list)) and len(coordinates) == 4:
        values: list[object] = list(coordinates)
        if not all(_is_number(v) for v in values):
            raise ValueError(COORDINATES_ERROR)
        left, bottom, right, top = (float(v) for v in values)  # type: ignore[arg-type]
        if left == right:
            raise ValueError(f"Degenerate coordinates: left and right are equal ({left}, {right})")
        if bottom == top:
            raise ValueError(f"Degenerate coordinates: bottom and top are equal ({bottom}, {top})")
        return left, bottom, right, top
    raise ValueError(COORDINATES_ERROR)


def _fit(coordinates: Coordinates, screen: tuple[int, int]) -> tuple[int, int]:
    """Largest size inside `screen` with the same aspect ratio as the coordinates."""
    left, bottom, right, top = coordinates
    ratio = abs(right - left) / abs(top - bottom)
    width, height = screen
    if ratio < width / height:
        width = max(1, round(ratio * height))
    else:
        height = max(1, round(width / ratio))
    return width, height


@dataclass(frozen=True, slots=True)
class Viewport:
    width: int
    height: int
    left: float
    bottom: float
    right: float
    top: float

    def __post_init__(self) -> None:
        check_size((self.width, self.height))
        check_coordinates((self.left, self.bottom, self.right, self.top))

    @classmethod
    def resolve(cls, size: object, coordinates: object, screen: tuple[int, int]) -> 'Viewport':
        """Build a viewport from the user's arguments.

        size -- (width, height), 'FULL' (the whole screen) or 'FIT' (the largest size
                with the aspect ratio of `coordinates`; same as 'FULL' without coordinates).
        coordinates -- (left, bottom, right, top). Default is (0, 0, width, height).
        A size bigger than the screen is reduced to it, and the coordinates are scaled to fit.

        Raises ValueError when an argument is not valid.
        """
        coords = None if coordinates is None else check_coordinates(coordinates)
        if isinstance(size, str):
            mode = size.upper()
            if mode == 'FULL' or (mode == 'FIT' and coords is None):
                requested = screen
            elif mode == 'FIT':
                assert coords is not None
                requested = _fit(coords, screen)
            else:
                raise ValueError(SIZE_ERROR)
        else:
            requested = check_size(size)
        if coords is None:
            coords = (0.0, 0.0, float(requested[0]), float(requested[1]))
        width = min(requested[0], screen[0])
        height = min(requested[1], screen[1])
        return cls(width, height, *coords)

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height

    @property
    def coordinates(self) -> Coordinates:
        return self.left, self.bottom, self.right, self.top

    @property
    def scale(self) -> tuple[float, float]:
        """Pixels per user unit on each axis."""
        return abs(self._sx), abs(self._sy)

    @property
    def center(self) -> tuple[float, float]:
        return (self.right + self.left) / 2, (self.top + self.bottom) / 2

    @property
    def _sx(self) -> float:
        return self.width / (self.right - self.left)

    @property
    def _sy(self) -> float:
        return self.height / (self.top - self.bottom)

    def to_pixels(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.left) * self._sx, (self.top - y) * self._sy

    def to_pixels_flat(self, coords: Sequence[float]) -> list[float]:
        """Convert x0, y0, x1, y1, ... to pixel coordinates."""
        if len(coords) % 2:
            raise ValueError("Odd number of coordinates")
        if not all(_is_number(c) for c in coords):
            raise ValueError("Coordinates must be finite numbers")
        sx, sy = self._sx, self._sy
        return [(c - self.left) * sx if i % 2 == 0 else (self.top - c) * sy
                for i, c in enumerate(coords)]

    def delta_to_pixels(self, dx: float, dy: float) -> tuple[float, float]:
        return dx * self._sx, -dy * self._sy

    def to_user(self, px: float, py: float) -> tuple[float, float]:
        return self.left + px / self._sx, self.top - py / self._sy



class _PostscriptCanvas(Protocol):
    def postscript(self, *, height: int, width: int, pagewidth: str) -> str: ...


class _MovableCanvas(Protocol):
    def move(self, tag: str | int, x: float, y: float) -> None: ...


class EasyPaintException(Exception):
    def __init__(self, message: str, value: object = None) -> None:
        self.value = value
        self.message = message
        super().__init__(self.message)


class EasyPaint(ABC):
    """Window with a canvas.

    Drawing methods (create_*) raise EasyPaintException once the window is closing;
    the rest of the public methods do nothing in that case.
    """

    __slots__ = ('_title', '_background', '_root', '_canvas', '_viewport', '_screensize', 'closing')

    _title: str
    _background: str
    _root: tkinter.Tk
    _canvas: tkinter.Canvas
    _viewport: Viewport
    _screensize: tuple[int, int]
    closing: bool

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if self.closing: return
        self._title = value
        self._root.title(value)

    @property
    def background(self) -> str:
        return self._background

    @background.setter
    def background(self, value: str) -> None:
        self.easypaint_configure(background=value)

    @property
    def size(self) -> tuple[int, int]:
        """Canvas size in pixels (read-only; use easypaint_configure to change it)."""
        return self._viewport.size

    @property
    def coordinates(self) -> tuple[float, float, float, float]:
        """(left, bottom, right, top) (read-only; use easypaint_configure to change it)."""
        return self._viewport.coordinates

    @property
    def left(self) -> float:
        return self._viewport.left

    @property
    def right(self) -> float:
        return self._viewport.right

    @property
    def top(self) -> float:
        return self._viewport.top

    @property
    def bottom(self) -> float:
        return self._viewport.bottom

    @property
    def scale(self) -> tuple[float, float]:
        """Pixels per coordinate unit in x and y."""
        return self._viewport.scale

    @property
    def center(self) -> tuple[float, float]:
        return self._viewport.center

    def __init__(self) -> None:
        self.closing = False
        self._background = 'white'

        self._root = tkinter.Tk()
        # maxsize() puede abarcar varios monitores, y su alto cambia tras abrir la primera ventana:
        # el ancho se limita a la pantalla principal y al alto se le resta el espacio del sistema
        # (barra de menús, barra de título, dock/barra de tareas). Si la ventana no cabe, el sistema
        # puede dejarla en 200x200 o sacarla de la pantalla.
        max_w, _ = self._root.maxsize()
        self._screensize = (min(max_w, self._root.winfo_screenwidth()),
                            self._root.winfo_screenheight() - WINDOW_DECORATION_HEIGHT)
        self._viewport = Viewport.resolve((DEFAULT_CANVAS_WIDTH, DEFAULT_CANVAS_HEIGHT), None, self._screensize)
        self.title = 'EasyPaint'
        self._root.resizable(width=False, height=False)
        self._root.protocol("WM_DELETE_WINDOW", self.close)
        self._root.bind('<KeyPress>', lambda e: self.on_key_press(e.keysym))
        self._root.bind('<KeyRelease>', lambda e: self.on_key_release(e.keysym))

        self._canvas = tkinter.Canvas(self._root, borderwidth=0, highlightthickness=0,
                                      height=self._viewport.height, width=self._viewport.width,
                                      background=self._background)
        self._canvas.pack(padx=0, pady=0)
        self._canvas.bind('<Button>', self._on_mouse_button)
        self._canvas.bind('<ButtonRelease>', self._on_mouse_release)
        self._canvas.bind('<B1-Motion>', lambda e: self._on_mouse_motion(1, e))
        self._canvas.bind('<B2-Motion>', lambda e: self._on_mouse_motion(2, e))
        self._canvas.bind('<B3-Motion>', lambda e: self._on_mouse_motion(3, e))
        self._canvas.bind('<Leave>', self._on_mouse_leave)

    def easypaint_configure(self, size: tuple[int, int] | str | None = None,
                            coordinates: tuple[float, float, float, float] | None = None,
                            title: str | None = None,
                            background: str | None = None) -> None:
        """Configure the window. Every argument is optional; None means "do not change".

        The change is atomic: if an argument is not valid, nothing is modified.
        Changing the size or the coordinates erases the canvas.

        Arguments:
            size -- (width, height) in pixels, or
                    'FULL' : max available size, or
                    'FIT'  : max available size keeping the aspect ratio of 'coordinates'
                             (same as 'FULL' when 'coordinates' is None).
                    When omitted, the current size is kept. A size bigger than the screen
                    is reduced to it.

            coordinates -- (left, bottom, right, top): the coordinates of the edges of the canvas.
                    When omitted but 'size' is given, it is (0, 0, width, height).
                    When both are omitted, the current coordinates are kept.

            title -- window title

            background -- color name
        """
        if self.closing:
            return

        viewport: Viewport | None = None
        if size is not None or coordinates is not None:
            try:
                viewport = Viewport.resolve(self._viewport.size if size is None else size,
                                            coordinates, self._screensize)
            except ValueError as e:
                raise EasyPaintException(f"easypaint_configure: {e}") from e

        options: dict[str, Any] = {}
        if viewport is not None:
            options.update(width=viewport.width, height=viewport.height)
        if background is not None:
            options['background'] = background
        if options:
            try:
                self._canvas.configure(**options)
            except tkinter.TclError as e:
                raise EasyPaintException(f"easypaint_configure: {e}") from e

        if background is not None:
            self._background = background
        if viewport is not None:
            self._viewport = viewport
            self.erase()
            self._keep_window_on_screen()
        if title is not None:
            self.title = title

    # PRIVATE METHODS ----------------------------------------------------------------

    def _keep_window_on_screen(self) -> None:
        """Moves the window, if needed, so that a window that has grown does not go off the screen."""
        root = self._root
        title_bar = max(root.winfo_rooty() - root.winfo_y(), WINDOW_TITLE_BAR)
        x = max(0, min(root.winfo_x(), root.winfo_screenwidth() - self._viewport.width))
        y = max(0, min(root.winfo_y(),
                       root.winfo_screenheight() - self._viewport.height - title_bar - WINDOW_MARGIN))
        if (x, y) != (root.winfo_x(), root.winfo_y()):
            root.geometry(f'+{x}+{y}')

    def _canvas_postscript(self) -> str:
        return cast(_PostscriptCanvas, self._canvas).postscript(height=self._viewport.height,
                                                                width=self._viewport.width,
                                                                pagewidth='20.0c')

    def _canvas_move(self, tag: str | int, x: float, y: float) -> None:
        cast(_MovableCanvas, self._canvas).move(tag, x, y)

    def _draw(self, kind: str, coords: Sequence[float], **args: Any) -> int:
        """Create a canvas item of the given kind from coordinates in user units."""
        name = f'create_{kind}'
        if self.closing:
            raise EasyPaintException(f"Cannot {name}: EasyPaint is closing")
        try:
            pixels = self._viewport.to_pixels_flat(coords)
        except (TypeError, ValueError) as e:
            raise EasyPaintException(f"Wrong coordinates in {name}: {tuple(coords)}") from e
        try:
            return getattr(self._canvas, name)(*pixels, **args)
        except tkinter.TclError as e:
            raise EasyPaintException(f"{name}: {e}") from e

    def _on_mouse_release(self, event: tkinter.Event) -> None:
        if self.closing: return
        x, y = self._viewport.to_user(event.x, event.y)
        self.on_mouse_release(event.num, x, y)

    def _on_mouse_button(self, event: tkinter.Event) -> None:
        if self.closing: return
        x, y = self._viewport.to_user(event.x, event.y)
        self.on_mouse_button(event.num, x, y)

    def _on_mouse_motion(self, button: int, event: tkinter.Event) -> None:
        if self.closing: return
        x, y = self._viewport.to_user(event.x, event.y)
        self.on_mouse_motion(button, x, y)

    def _on_mouse_leave(self, event: tkinter.Event) -> None:
        if self.closing: return
        self.on_mouse_leave(event)

    # -----------------------------------------------------------------

    def on_mouse_release(self, button: int, x: float, y: float) -> None:
        pass

    def on_mouse_button(self, button: int, x: float, y: float) -> None:
        pass

    def on_mouse_motion(self, button: int, x: float, y: float) -> None:
        pass

    def on_mouse_leave(self, event: tkinter.Event) -> None:
        pass

    def on_key_press(self, keysym: str) -> None:
        pass

    def on_key_release(self, keysym: str) -> None:
        pass

    # -----------------------------------------------------------------

    def update(self) -> None:
        """Enter event loop until all pending events have been processed by Tcl.
        """
        if self.closing: return
        self._canvas.update()  # animaciones más suaves
        # self._canvas.update_idletasks()    # animaciones más bruscas y rapidas

    def create_rectangle(self, x1: float, y1: float, x2: float, y2: float, color: str = 'black',
                         fill: str | None = None, **args: Any) -> int:
        """Draws a rectangle

        Arguments:
            x1, y1 -- one corner coordinates

            x2, y2 -- opposite corner coordinates

            color -- color name (default is 'black')

            fill -- fill color. Default is no fill.

        Returns:
            Canvas item identifier.
        """
        args['outline'] = color
        if fill is not None: args['fill'] = fill
        return self._draw('rectangle', (x1, y1, x2, y2), **args)

    def create_filled_rectangle(self, x1: float, y1: float, x2: float, y2: float, color: str = 'black',
                                fill: str | None = None, **args: Any) -> int:
        """Draws a filled rectangle.

        Arguments:
            x1, y1 -- one corner coordinates

            x2, y2 -- opposite corner coordinates

            color -- color name (default is 'black')

            fill -- color name (default is same as color)

        Returns:
            Canvas item identifier.
        """
        if fill is None: fill = color
        return self.create_rectangle(x1, y1, x2, y2, color, fill, **args)

    def create_circle(self, x: float, y: float, radius: float, color: str = 'black',
                      fill: str | None = None, **args: Any) -> int:
        """Draws a circle (an ellipse if the x and y scales are different).

        Arguments:
            x, y -- point coordinates

            radius -- float

            color -- color name (default is 'black')

            fill -- fill color. Default is no fill.

        Returns:
            Canvas item identifier.
        """
        args['outline'] = color
        if fill is not None: args['fill'] = fill
        return self._draw('oval', (x - radius, y - radius, x + radius, y + radius), **args)

    def create_filled_circle(self, x: float, y: float, radius: float, color: str = 'black',
                             fill: str | None = None, **args: Any) -> int:
        """Draws a filled circle.

        Arguments:
            x, y -- point coordinates

            radius -- float

            color -- color name (default is 'black')

            fill -- color name (default is same as color)

        Returns:
            Canvas item identifier.
        """
        if fill is None: fill = color
        return self.create_circle(x, y, radius, color, fill, **args)

    def create_polygon(self, *params: float, color: str = 'black', fill: str | None = None,
                       **args: Any) -> int:
        """Draws a polygon.

        Arguments:
            x0, y0, x1, y1, ...  -- point coordinates

            color -- outline color name (default is 'black')

            fill -- fill color. Default is no fill.

        Returns:
            Canvas item identifier.
        """
        args['fill'] = '' if fill is None else fill
        args['outline'] = color
        return self._draw('polygon', params, **args)

    def create_filled_polygon(self, *params: float, color: str = 'black', fill: str | None = None,
                              **args: Any) -> int:
        """Draws a filled polygon.

        Arguments:
            x0, y0, x1, y1, ...  -- point coordinates

            color -- outline color name (default is 'black')

            fill -- color name (default is same as color)

        Returns:
            Canvas item identifier.
        """
        if fill is None:
            fill = color
        return self.create_polygon(*params, color=color, fill=fill, **args)

    def create_point(self, x: float, y: float, color: str = 'black', **args: Any) -> int:
        """Draws a point (2x2 pixels centered on the position).

        Arguments:
            x, y -- point coordinates

            color -- color name (default is 'black')

        Returns:
            Canvas item identifier.
        """
        if self.closing:
            raise EasyPaintException("Cannot create_point: EasyPaint is closing")
        try:
            xb, yb = self._viewport.to_pixels(x, y)
        except (TypeError, ValueError) as e:
            raise EasyPaintException(f"Wrong coordinates in create_point: {(x, y)}") from e
        args['fill'] = color
        args['outline'] = color
        try:
            return self._canvas.create_rectangle(xb - 1, yb - 1, xb + 1, yb + 1, **args)
        except tkinter.TclError as e:
            raise EasyPaintException(f"create_point: {e}") from e

    def create_line(self, x1: float, y1: float, x2: float, y2: float, color: str = 'black',
                    **args: Any) -> int:
        """Draws a line between two points.

        Arguments:
            x1, y1 -- start point coordinates
            x2, y2 -- end point coordinates
            color -- color name (default is 'black')

        Returns:
            Canvas item identifier.
        """
        args['fill'] = color
        return self._draw('line', (x1, y1, x2, y2), **args)

    def create_text(self, x: float, y: float, text: str, font_size: int = 10,
                    anchor: str = 'center', color: str = 'black', justify: str = "left",
                    **args: Any) -> int:
        """Draws a line of text.

        Arguments:
            x, y -- point coordinates

            text -- string

            font_size -- int (default is 10)

            anchor -- string (default is 'center')

            color -- color name (default is 'black')

            justify -- string (default is 'left')

        Returns:
            Canvas item identifier.
        """
        args['text'] = text
        args['anchor'] = anchor.lower()
        args['fill'] = color
        args['justify'] = justify
        args['font'] = ('courier', int(font_size * 1.15 + 2), 'bold')
        return self._draw('text', (x, y), **args)

    def erase(self, *param: str | int) -> None:
        """Remove one or more canvas items from the canvas.

        Uses:
                erase() -- clean the canvas

                erase(id1, id2, ...) -- remove several items

                erase(tag_or_id) -- remove a single item
        """
        if self.closing: return
        try:
            self._canvas.delete(*(param or ('all',)))
        except tkinter.TclError as e:
            raise EasyPaintException(f"Wrong id in erase: {param}") from e

    def save_eps(self, nombre: str) -> None:
        """Write the current canvas contents to a PostScript file.

        Raises EasyPaintException if the file cannot be written.
        """
        if self.closing:
            raise EasyPaintException("Cannot save EPS: EasyPaint is closing")
        data = self._canvas_postscript()
        try:
            with open(nombre, 'w', encoding='utf-8') as f:
                f.write(data)
        except OSError as e:
            raise EasyPaintException(f"save_eps: {e}") from e

    def move(self, tag: str | int, x: float, y: float) -> None:
        """Move an item or tag by the given delta (in coordinate units).
        """
        if self.closing: return
        try:
            xb, yb = self._viewport.delta_to_pixels(x, y)
        except TypeError as e:
            raise EasyPaintException(f"Wrong coordinates in move: x={x}, y={y}") from e
        try:
            self._canvas_move(tag, xb, yb)
        except tkinter.TclError as e:
            raise EasyPaintException(f"move: {e}") from e

    def close(self) -> None:
        """Terminates the program
        """
        if self.closing: return
        self.closing = True
        self._root.quit()
        self._root.destroy()

    def run(self) -> None:
        """ Launch the mainloop
        """
        if self.closing: return
        self.main()
        if self.closing: return
        self._root.mainloop()

    def after(self, time: int, f: Callable[[], None]) -> None:
        """Call a callback once after the given delay.

        Arguments:
            time -- integer that specifies the time in milliseconds

            f -- the function which shall be called
        """
        if self.closing: return
        self._root.after(time, f)

    def tag_lower(self, tag: str | int) -> None:
        """Lower an item or tag in the z-order.
        """
        if self.closing: return
        self._canvas.tag_lower(tag)

    def tag_raise(self, tag: str | int) -> None:
        """Raise an item or tag in the z-order.
        """
        if self.closing: return
        self._canvas.tag_raise(tag)

    @abstractmethod
    def main(self) -> None:
        pass


# --------------------------------------------------------------------------


if __name__ == "__main__":
    class Demo(EasyPaint):
        def on_key_press(self, keysym: str) -> None:
            self.close()

        def main(self) -> None:
            """Run the small interactive example used for manual testing."""
            width = 400
            height = 300
            size = (width, height)  # (width, height) or 'FIT' or 'FULL'

            self.easypaint_configure(size=size,
                                     coordinates=(0, height, width, 0))
            self.create_filled_rectangle(10, 10, width - 10, height - 10, "black", "white")
            x, y = self.center
            self.create_text(x, y, "To exit press any key\nor\nclose the window", 14, justify="center")
            #self.save_eps("kk.eps")


    Demo().run()
