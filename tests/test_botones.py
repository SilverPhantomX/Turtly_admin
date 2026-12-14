import unittest
from types import SimpleNamespace

from kivy.app import App
from kivy.base import EventLoop
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivymd.app import MDApp

from views.calendario import CalendarioScreen
from views.componentes import BotonAncho
from views.estilos import AZUL, GRIS_TEXTO
from views.inicio import InicioScreen
from views.reservas import ReservasScreen


class AppPrueba(MDApp):
    notificaciones_sin_leer = NumericProperty(0)
    preferencias = SimpleNamespace(obtener=lambda _: False)


class ComprobacionBotones(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, App, "_running_app", App.get_running_app())
        self.app = AppPrueba()

    def renderizar(self, pantalla, ancho=320, alto=620):
        pantalla.size_hint = (None, None)
        pantalla.size = (dp(ancho), dp(alto))
        Window.add_widget(pantalla)
        self.addCleanup(Window.remove_widget, pantalla)
        self.dibujar()

    @staticmethod
    def dibujar():
        for _ in range(4):
            EventLoop.idle()

    def comprobar_boton(self, boton):
        self.assertIsNone(boton.size_hint_y)
        self.assertAlmostEqual(boton.height, dp(48))
        self.assertAlmostEqual(boton.etiqueta.center_y, boton.height / 2)
        self.assertLessEqual(boton.etiqueta.right, boton.width)
        if boton.icono:
            self.assertAlmostEqual(boton.icono.center_y, boton.height / 2)
            self.assertLess(boton.icono.right, boton.etiqueta.x)
            self.assertAlmostEqual((boton.icono.x + boton.etiqueta.right) / 2, boton.width / 2)

    def test_accesos_rapidos_reservan_dos_filas(self):
        pantalla = InicioScreen()
        self.renderizar(pantalla)
        grilla = pantalla.acceso_reservas.parent
        self.assertEqual(len(grilla.children), 4)
        self.assertAlmostEqual(grilla.height, dp(104))
        self.assertEqual(len({boton.y for boton in grilla.children}), 2)
        for boton in grilla.children:
            self.comprobar_boton(boton)
            self.assertIsInstance(boton, BotonAncho)
            self.assertEqual(boton.line_color, AZUL)
            self.assertGreater(boton.radius[0], 0)

    def test_reservas_separa_controles_y_alinea_iconos(self):
        pantalla = ReservasScreen()
        self.renderizar(pantalla)
        verificar = pantalla.boton_verificar_codigo
        calendario = pantalla.boton_calendario
        self.comprobar_boton(verificar)
        self.comprobar_boton(calendario)
        self.assertGreaterEqual(verificar.y - calendario.top, dp(8))
        self.assertNotEqual(verificar.line_color, AZUL)
        self.assertEqual(tuple(verificar.etiqueta.disabled_color), GRIS_TEXTO)
        verificar.disabled = False
        self.assertEqual(verificar.line_color, AZUL)
        verificar.state = "down"
        self.assertGreater(verificar.md_bg_color[3], 0)
        verificar.state = "normal"
        self.assertEqual(verificar.md_bg_color[3], 0)

    def test_calendario_horizontal_reserva_altura_para_sus_filtros(self):
        pantalla = CalendarioScreen()
        self.renderizar(pantalla, ancho=620, alto=320)
        for boton in (pantalla.boton_fecha, pantalla.boton_recurso, pantalla.boton_servicio):
            self.comprobar_boton(boton)
            self.assertGreaterEqual(boton.parent.height, boton.height)
        self.assertGreater(pantalla.boton_fecha.y, pantalla.boton_recurso.top)
