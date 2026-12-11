from math import ceil, floor

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.relativelayout import RelativeLayout
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView

from views.estilos import AZUL_SUAVE
from views.grilla_calendario import ALTO_POR_MINUTO, ANCHO_EJE, GrillaCalendario


class PanelCalendario(MDBoxLayout):
    """Fija las horas y las cabeceras mientras una sola superficie recibe los gestos."""

    def __init__(self, eje, recursos, proyectar, abrir_reserva, posicion=None):
        super().__init__(orientation="vertical")
        self.eje = eje
        self.recursos = list(recursos.items())
        self.proyectar = proyectar
        self.abrir_reserva = abrir_reserva
        self.posicion_pendiente = posicion
        self.columnas = {}
        self.ancho_columna = dp(185)
        self.inicializado = False

        encabezado = MDBoxLayout(size_hint_y=None, height=dp(34), md_bg_color=AZUL_SUAVE)
        encabezado.add_widget(MDLabel(text="Hora", halign="center", size_hint_x=None, width=ANCHO_EJE))
        self.cabecera_scroll = MDScrollView(do_scroll_x=False, do_scroll_y=False)
        self.cabeceras = MDBoxLayout(size_hint_x=None)
        for _, nombre in self.recursos:
            self.cabeceras.add_widget(MDLabel(
                text=nombre, halign="center", padding=(dp(6), 0),
                shorten=True, shorten_from="right", font_style="Label", role="medium",
            ))
        self.cabecera_scroll.add_widget(self.cabeceras)
        encabezado.add_widget(self.cabecera_scroll)
        self.add_widget(encabezado)

        cuerpo = MDBoxLayout()
        horas = MDScrollView(size_hint_x=None, width=ANCHO_EJE, do_scroll_x=False, do_scroll_y=False)
        escala = GrillaCalendario(eje, [], [], [], solo_eje=True)
        horas.add_widget(escala)
        cuerpo.add_widget(horas)
        self.scroll = MDScrollView(do_scroll_x=len(self.recursos) > 1, scroll_type=["content", "bars"])
        self.contenido = RelativeLayout(size_hint=(None, None), height=escala.height)
        self.scroll.add_widget(self.contenido)
        cuerpo.add_widget(self.scroll)
        self.add_widget(cuerpo)

        def sincronizar(_, posicion_y):
            horas.scroll_y = posicion_y

        self.actualizar = Clock.create_trigger(self._actualizar)
        self.scroll.bind(width=self.actualizar, height=self.actualizar, scroll_x=self.actualizar, scroll_y=sincronizar)
        self.actualizar()

    def _actualizar(self, _):
        if not self.parent or self.scroll.width <= 0 or self.scroll.height <= 0:
            return
        cantidad = len(self.recursos)
        ancho = self.scroll.width
        self.ancho_columna = ancho if cantidad == 1 else max(dp(185), ancho / cantidad)
        self.cabeceras.width = self.contenido.width = self.ancho_columna * cantidad
        if not self.inicializado:
            self.inicializado = True
            if self.posicion_pendiente is not None:
                self.scroll.scroll_x, self.scroll.scroll_y = self.posicion_pendiente
            else:
                franjas, _, tramos = self.proyectar(self.recursos[0][0])
                inicio = min([a for a, _ in franjas] + [t.inicio for t in tramos], default=0)
                recorrido = max(1, self.contenido.height - self.scroll.height)
                self.scroll.scroll_y = max(0, 1 - max(0, inicio - 30) * ALTO_POR_MINUTO / recorrido)

        self.cabecera_scroll.scroll_x = self.scroll.scroll_x
        izquierda = max(0, min(1, self.scroll.scroll_x)) * max(0, self.contenido.width - ancho)
        desde = max(0, floor(izquierda / self.ancho_columna) - 1)
        hasta = min(cantidad, ceil((izquierda + ancho) / self.ancho_columna) + 1)
        for indice in list(self.columnas):
            if not desde <= indice < hasta:
                self.contenido.remove_widget(self.columnas.pop(indice))
        for indice in range(desde, hasta):
            if indice not in self.columnas:
                franjas, marcas, tramos = self.proyectar(self.recursos[indice][0])
                grilla = GrillaCalendario(
                    self.eje, franjas, marcas, tramos, abrir=self.abrir_reserva,
                    size_hint_x=None, width=self.ancho_columna,
                )
                self.columnas[indice] = grilla
                self.contenido.add_widget(grilla)
            self.columnas[indice].x = indice * self.ancho_columna
            self.columnas[indice].width = self.ancho_columna
