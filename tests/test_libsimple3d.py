import unittest

from easypaint.libsimple3d import (Escena3D, Objeto3D, Punto3D,
                                   OCULTAR_NO, OCULTAR_SI, OCULTAR_CARAS_TRASERAS)

CARAS = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]


def cubo() -> Objeto3D:
    return Objeto3D([Punto3D(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], CARAS)


class Libsimple3dTests(unittest.TestCase):
    def test_constructor_with_faces_builds_lines(self):
        o = cubo()
        self.assertEqual(len(o.caras), 6)
        self.assertEqual(len(o.carasP), 6)
        self.assertEqual(len(o.lineasR), 13)  # 12 aristas + la posición 0 de relleno

    def test_copy_keeps_line_counter(self):
        o = cubo()
        c = o.copia()
        self.assertEqual(c.numLin, o.numLin)
        self.assertEqual(len(c.caras), 6)

    def test_visible_lines_by_mode(self):
        expected = {OCULTAR_NO: 12, OCULTAR_SI: 9, OCULTAR_CARAS_TRASERAS: 9}
        for mode, n in expected.items():
            with self.subTest(mode=mode):
                escena = Escena3D(ocultar=mode)
                escena.insertar(cubo())
                escena.puntoVista(Punto3D(3, 4, -8))
                self.assertEqual(len(escena.dibuja()), n)

    def test_degenerate_face_does_not_crash(self):
        o = Objeto3D([Punto3D(0, 0, 0)] * 3, [[0, 1, 2]])
        escena = Escena3D()
        escena.insertar(o)
        escena.puntoVista(Punto3D(3, 4, -8))
        escena.dibuja()

    def test_point_in_observer_plane_is_not_projected(self):
        o = Objeto3D([Punto3D(0, 0, 0), Punto3D(1, 0, 5)])
        o.puntos3dT = list(o.puntos3d)
        o.proyectar(100, 0.0)
        self.assertTrue(o.puntos3dT[0].detras)
        self.assertEqual(o.puntos3dT[0].proy, (0.0, 0.0))
        self.assertFalse(o.puntos3dT[1].detras)

    def test_normaliza_zero_vector(self):
        self.assertFalse(Punto3D(0, 0, 0).normaliza())
        p = Punto3D(3, 0, 4)
        self.assertTrue(p.normaliza())
        self.assertAlmostEqual(p.x ** 2 + p.y ** 2 + p.z ** 2, 1.0)


if __name__ == '__main__':
    unittest.main()
