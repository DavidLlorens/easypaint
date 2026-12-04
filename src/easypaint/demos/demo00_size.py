#!/usr/bin/env python3
"""
Created on 28/09/2021

@author: David Llorens
@contact: dllorens@lsi.uji.es
@copyright: Universitat Jaume I de Castelló (2021)
"""
from easypaint import EasyPaint


class Demo1(EasyPaint):
    def on_key_press(self, keysym: str) -> None:
        self.close()

    def main(self) -> None:
        # (x1, y1, x2, y2) son los bordes del lienzo: (0, 0) esquina inferior izquierda
        x1, y1, x2, y2 = (0, 0, 400, 400)
        self.easypaint_configure(title='Demo 0 - Window size and window coordinates',
                                 background='white',
                                 size=(400, 400),
                                 coordinates=(x1, y1, x2, y2))
        print(self.scale, self.size, self.coordinates)

        # Marco 1 unidad dentro del borde para que se vea completo
        c = 'red'
        self.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1, c)

        # escribe texto
        self.create_text((x1 + x2) / 2, (y1 + y2) / 2, "Press any key to exit", 12, 'c')


Demo1().run()
