# EasyPaint

Biblioteca didáctica de dibujo sobre `tkinter.Canvas` para Python 3.12 o superior.
Dibujas con tu propio sistema de coordenadas (decimales y ejes invertidos incluidos), sin preocuparte de los píxeles.

## Instalación

```bash
pip install easypaint      # versión publicada
pip install -e .           # desde este repositorio, en modo editable
```

Requiere *tkinter*: viene con Python en MS Windows y macOS; en Ubuntu hay que instalar `python3-tk`.

## Uso rápido

Hereda de `EasyPaint` y define `main()`:

```python
from easypaint import EasyPaint


class Demo(EasyPaint):
    def main(self) -> None:
        self.easypaint_configure(size=(400, 300), coordinates=(0, 0, 400, 300))
        self.create_text(200, 150, "Hola EasyPaint", 16, justify="center")


Demo().run()
```

Las demos están en [src/easypaint/demos/](src/easypaint/demos/) y se lanzan con
`python -m easypaint.demos.demo01_primitives` (o `python src/easypaint/demos/demo01_primitives.py`).

## Coordenadas

`coordinates=(left, bottom, right, top)` son los **bordes** del lienzo; por defecto `(0, 0, ancho, alto)`.
El punto `(x, y)` se dibuja en el píxel `((x-left)·ancho/(right-left), (top-y)·alto/(top-bottom))`.
Se admiten ejes invertidos (`top < bottom`) y valores decimales.

Un elemento dibujado justo en el borde derecho o inferior queda recortado o fuera: deja un margen si quieres ver el trazo completo.

### `easypaint_configure(size=None, coordinates=None, title=None, background=None)`

Todos los parámetros son opcionales; `None` significa «no cambiar».

| `size` | Significado |
|---|---|
| `(ancho, alto)` | Enteros positivos, en píxeles. Si exceden la pantalla se reducen. |
| `'FULL'` | Toda la pantalla. |
| `'FIT'` | El mayor tamaño que conserva la proporción de `coordinates` (sin `coordinates`, equivale a `FULL`). |

- Si solo das `size`, las coordenadas pasan a `(0, 0, ancho, alto)`; si solo das `coordinates`, se mantiene el tamaño.
- Si cambian `size` o `coordinates`, el lienzo se borra.
- La llamada es **atómica**: con un argumento inválido (`ValueError`/`EasyPaintException`) no se modifica nada.
- `size` y `coordinates` son propiedades de solo lectura; `title` y `background` se pueden asignar.
  También hay `left`, `right`, `top`, `bottom`, `scale` y `center`.

## Dibujo

| Método | Dibuja |
|---|---|
| `create_line(x1, y1, x2, y2, color)` | Línea |
| `create_rectangle` / `create_filled_rectangle(x1, y1, x2, y2, color)` | Rectángulo (vacío / relleno) |
| `create_circle` / `create_filled_circle(x, y, radius, color)` | Círculo (vacío / relleno) |
| `create_polygon` / `create_filled_polygon(*coords, color)` | Polígono (vacío / relleno) |
| `create_point(x, y, color)` | Punto de 2×2 píxeles |
| `create_text(x, y, text, font_size, ...)` | Texto |

Todos devuelven un identificador y aceptan `tag=` para agruparlos. Con él puedes usar
`erase(*ids_o_tags)` (sin argumentos borra todo), `move(tag, dx, dy)`, `tag_raise`, `tag_lower`,
`save_eps(nombre)` (lanza `EasyPaintException` si falla), `after(ms, f)`, `update()` y `close()`.

## Eventos

Sobrescribe los que necesites; reciben coordenadas de usuario:

`on_mouse_button(button, x, y)`, `on_mouse_release(button, x, y)`, `on_mouse_motion(button, x, y)`,
`on_mouse_leave(event)`, `on_key_press(keysym)`, `on_key_release(keysym)`.

## 3D: `libsimple3d`

Módulo sencillo de gráficos 3D de alambre (`Punto3D`, `Objeto3D`, `Escena3D`) con tres modos:
`OCULTAR_NO`, `OCULTAR_SI` (líneas ocultas) y `OCULTAR_CARAS_TRASERAS`.
`Escena3D.dibuja()` devuelve segmentos `(x1, y1, x2, y2, color)` listos para `create_line`. Ejemplo: `demo03_3d.py`.

## Migración desde 1.x

- `coordinates=(0, 0, w-1, h-1)` pasa a `(0, 0, w, h)`; `size=(w+1, h+1)` con `coordinates=(0, 0, w, h)` pasa a `size=(w, h)`.
- `obj.size = ...` y `obj.coordinates = ...` ya no existen: usa `easypaint_configure(...)`.
- `easypaint_configure()` ya no restablece título y fondo ni usa `'FIT'` por defecto.
- `save_eps()` lanza excepción en vez de devolver 0 o 1.

## Desarrollo

```bash
PYTHONPATH=src python -m unittest discover -s tests   # los tests de ventana se saltan sin display
```

Para publicar una versión, ver [CAMBIAR_VERSION.txt](CAMBIAR_VERSION.txt).
