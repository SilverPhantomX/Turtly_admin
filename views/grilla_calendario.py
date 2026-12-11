from kivy.graphics import Canvas, Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.widget import Widget

from views.estilos import AZUL, AZUL_SUAVE, BLANCO, BORDE, GRIS_ICONO, GRIS_SUAVE, GUINDA
from views.formato_reservas import COLORES_ESTADO


ALTO_POR_MINUTO = dp(1.8)
MARGEN = dp(14)
ANCHO_EJE = dp(78)


class BloqueReserva(ButtonBehavior, Widget):
    def __init__(self, tramo, abrir, **kwargs):
        super().__init__(**kwargs)
        self.tramo = tramo
        self.bind(on_release=lambda *_: abrir(tramo.id_reserva))


class GrillaCalendario(RelativeLayout):
    def __init__(self, eje, franjas, marcas_intervalo, tramos, *, solo_eje=False, abrir=None, **kwargs):
        super().__init__(size_hint_y=None, height=eje.duracion * ALTO_POR_MINUTO + 2 * MARGEN, **kwargs)
        self.horas = eje.horas()
        self.franjas = franjas
        self.marcas_intervalo = marcas_intervalo
        self.tramos = tramos
        self.solo_eje = solo_eje
        self.abrir = abrir
        # RelativeLayout ya instala su transformación de coordenadas en canvas.before.
        self.capa_grilla = Canvas()
        self.canvas.before.add(self.capa_grilla)
        self.bind(width=self.dibujar)
        self.dibujar()

    def y_minuto(self, minuto):
        return self.height - MARGEN - minuto * ALTO_POR_MINUTO

    def dibujar(self, *args):
        self.clear_widgets()
        self.capa_grilla.clear()
        if self.solo_eje:
            with self.capa_grilla:
                Color(*BLANCO)
                Rectangle(size=self.size)
                Color(*BORDE)
                Line(points=(self.width - 1, MARGEN, self.width - 1, self.height - MARGEN))
            for minuto, texto in self.horas:
                self.add_widget(Label(
                    text=texto, font_size=sp(11), color=GRIS_ICONO,
                    size_hint=(None, None), size=(ANCHO_EJE, dp(20)),
                    pos=(0, self.y_minuto(minuto) - dp(10)),
                ))
            return
        ancho_eventos = self.width
        with self.capa_grilla:
            Color(*BLANCO)
            Rectangle(size=self.size)
            Color(*GRIS_SUAVE)
            Rectangle(pos=(0, MARGEN), size=(ancho_eventos, self.height - 2 * MARGEN))
            Color(*AZUL_SUAVE)
            for inicio, fin in self.franjas:
                Rectangle(pos=(0, self.y_minuto(fin)), size=(ancho_eventos, (fin - inicio) * ALTO_POR_MINUTO))
            Color(*AZUL)
            for minuto in self.marcas_intervalo:
                y = self.y_minuto(minuto)
                Line(points=(0, y, dp(8), y))
            Color(*BORDE)
            for minuto, _ in self.horas:
                y = self.y_minuto(minuto)
                Line(points=(dp(8), y, self.width, y))
            Line(points=(self.width - 1, MARGEN, self.width - 1, self.height - MARGEN))

        for tramo in self.tramos:
            ancho_carril = ancho_eventos / tramo.carriles
            ancho = max(0, ancho_carril - dp(2))
            alto = (tramo.fin - tramo.inicio) * ALTO_POR_MINUTO
            x = tramo.carril * ancho_carril + dp(1)
            y = self.y_minuto(tramo.fin)
            estado = "Pendiente" if tramo.estado == "Pendiente vencida" else tramo.estado
            color = GRIS_ICONO if tramo.otro_servicio else COLORES_ESTADO.get(estado, GUINDA)
            fondo = (*color[:3], 0.20) if tramo.historico else color
            with self.capa_grilla:
                Color(*fondo)
                RoundedRectangle(pos=(x, y), size=(ancho, alto), radius=[min(dp(4), alto / 2, ancho / 2)])
            if alto >= dp(13) and ancho >= dp(30):
                texto = tramo.titulo
                if tramo.estado and alto >= dp(34):
                    texto += "\n" + ("Otro servicio" if tramo.otro_servicio else tramo.estado)
                self.add_widget(Label(
                    text=texto, color=GRIS_ICONO if tramo.historico else BLANCO,
                    font_size=sp(11), halign="left", valign="middle", shorten=True,
                    text_size=(ancho - dp(8), alto), size_hint=(None, None),
                    size=(ancho, alto), pos=(x, y),
                ))
            if self.abrir is not None and tramo.id_reserva is not None:
                self.add_widget(BloqueReserva(
                    tramo, self.abrir, size_hint=(None, None), size=(ancho, alto), pos=(x, y),
                ))
