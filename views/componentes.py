"""
Widgets reutilizables de la interfaz (solo presentación, sin lógica de negocio).
Así cada pantalla arma su vista con las mismas piezas y el estilo queda en un solo lugar.
"""
from kivy.metrics import dp
from kivy.core.text import Label as MedidorTexto
from kivy.properties import ColorProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.logger import Logger
from kivy.uix.image import Image
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText, MDTextFieldLeadingIcon
from kivy.utils import platform
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonIcon, MDButtonText
from kivymd.uix.dialog import MDDialog, MDDialogButtonContainer, MDDialogHeadlineText, MDDialogSupportingText
from kivymd.uix.label import MDLabel, MDIcon

from views.estilos import AZUL, AZUL_SUAVE, BLANCO, GRIS_ICONO, GRIS_TEXTO, ALTO_BARRA, ANCHO_MAXIMO, LOGO, LOGO_BLANCO, BORDE


class TarjetaPulsable(ButtonBehavior, MDBoxLayout):
    color_base = ColorProperty(AZUL_SUAVE)

    def on_state(self, _, estado):
        self.md_bg_color = BORDE if estado == "down" else self.color_base


# ---------- estructura ----------

def banner(texto):
    """Barra superior azul con el título de la pantalla."""
    barra = MDBoxLayout(size_hint_y=None, height=ALTO_BARRA, md_bg_color=AZUL)
    barra.add_widget(MDLabel(text=texto, halign="center", bold=True,
                             theme_text_color="Custom", text_color=BLANCO))
    return barra



def icono_grande(icono, tamano=70):
    return MDButtonIcon(icon=icono, pos_hint={"center_x": 0.5},
                        theme_icon_color="Custom", icon_color=GRIS_ICONO,
                        theme_font_size="Custom", font_size=dp(tamano))


def registrar_error_imagen(*_):
    Logger.warning("Imágenes: no se pudo cargar un recurso remoto")


def tarjeta(*widgets, color=AZUL_SUAVE, accion=None):
    """Recuadro de presentación con una acción opcional sobre toda su superficie."""
    tipo = TarjetaPulsable if accion is not None else MDBoxLayout
    card = tipo(orientation="vertical", adaptive_height=True, padding=dp(16), spacing=dp(8),
                md_bg_color=color, radius=[dp(14)], line_color=BORDE)
    if accion is not None:
        card.color_base = color
        card.bind(on_release=accion)
    for widget in widgets:
        card.add_widget(widget)
    return card


def fila_dato(icono, titulo, valor_label):
    """Fila 'icono  Título / valor'. `valor_label` es un MDLabel que la vista actualiza."""
    fila = MDBoxLayout(adaptive_height=True, spacing=dp(12))
    fila.add_widget(MDIcon(icon=icono, theme_text_color="Custom", text_color=AZUL,
                           pos_hint={"center_y": 0.5}))
    textos = MDBoxLayout(orientation="vertical", adaptive_height=True)
    textos.add_widget(MDLabel(text=titulo, adaptive_height=True, font_style="Label", role="medium",
                              theme_text_color="Custom", text_color=GRIS_TEXTO))
    textos.add_widget(valor_label)
    fila.add_widget(textos)
    return fila


def fila_icono(icono, texto, color=AZUL):
    """Fila simple 'icono  texto' de una sola línea."""
    fila = MDBoxLayout(adaptive_height=True, spacing=dp(10))
    fila.add_widget(MDIcon(icon=icono, theme_text_color="Custom", text_color=color,
                           theme_font_size="Custom", font_size=dp(18), pos_hint={"center_y": 0.5}))
    fila.add_widget(MDLabel(text=texto, adaptive_height=True, font_style="Body", role="medium",
                            pos_hint={"center_y": 0.5}))
    return fila


def chip(texto, color):
    """Etiqueta pequeña con fondo de color (por ejemplo, el estado de una reserva)."""
    caja = MDBoxLayout(adaptive_size=True, padding=(dp(10), dp(4)), md_bg_color=color,
                       radius=[dp(10)], pos_hint={"center_y": 0.5})
    caja.add_widget(MDLabel(text=texto, adaptive_size=True, font_style="Label", role="medium",
                            bold=True, theme_text_color="Custom", text_color=BLANCO))
    return caja


def estado_vacio(icono, titulo, texto):
    """Mensaje centrado para cuando una lista no tiene elementos."""
    caja = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(8),
                       padding=(0, dp(60), 0, 0))
    caja.add_widget(icono_grande(icono, tamano=64))
    caja.add_widget(MDLabel(text=titulo, halign="center", bold=True, adaptive_height=True))
    caja.add_widget(MDLabel(text=texto, halign="center", adaptive_height=True,
                            font_style="Body", role="medium",
                            theme_text_color="Custom", text_color=GRIS_TEXTO))
    return caja


def indicador(icono, color, numero_label, texto):
    """Columna 'icono / número / texto' para resúmenes. `numero_label` lo actualiza la vista."""
    columna = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(2))
    columna.add_widget(MDIcon(icon=icono, theme_text_color="Custom", text_color=color,
                              pos_hint={"center_x": 0.5}))
    columna.add_widget(numero_label)
    columna.add_widget(MDLabel(text=texto, halign="center", adaptive_height=True,
                               font_style="Label", role="small",
                               theme_text_color="Custom", text_color=GRIS_TEXTO))
    return columna


# ---------- botones ----------

class BotonAncho(MDButton):
    """Botón de ancho flexible con altura fija para los contenedores adaptativos."""

    def __init__(self, texto, color, accion, icono=None, *, relleno=False, **kwargs):
        color_contenido = BLANCO if relleno else color
        self.etiqueta = MDButtonText(
            text=texto, theme_text_color="Custom", text_color=color_contenido,
            adaptive_size=False, adaptive_width=False, adaptive_height=True,
            size_hint=(None, None), halign="center", shorten=True,
            shorten_from="right", max_lines=1,
        )
        self.icono = MDButtonIcon(
            icon=icono, theme_icon_color="Custom", icon_color=color_contenido,
        ) if icono else None
        partes = (self.icono, self.etiqueta) if self.icono else (self.etiqueta,)
        self.color_accion = color
        sin_fondo = (0, 0, 0, 0)
        super().__init__(
            *partes, style="filled" if relleno else "outlined",
            theme_width="Custom", theme_height="Custom", size_hint=(1, None), height=dp(48),
            theme_bg_color="Custom", md_bg_color=color if relleno else sin_fondo,
            theme_line_color="Custom", line_color=sin_fondo if relleno else color,
            on_release=accion, **kwargs,
        )
        self.bind(width=self.adjust_pos, state=self.actualizar_color, disabled=self.actualizar_color)
        if self.icono:
            self.etiqueta.bind(text=self.adjust_pos, font_size=self.adjust_pos, font_name=self.adjust_pos)
        self.adjust_pos()
        self.actualizar_color()

    def adjust_pos(self, *_):
        margen = dp(12)
        ancho = max(0, self.width - margen * 2)
        izquierda = margen
        if self.icono:
            espacio_icono = self.icono.width + dp(8)
            medidor = MedidorTexto(font_size=self.etiqueta.font_size, font_name=self.etiqueta.font_name)
            ancho_texto = medidor.get_extents(self.etiqueta.text)[0] + dp(2)
            ancho = min(max(0, ancho - espacio_icono), ancho_texto)
            self.icono.x = max(margen, (self.width - ancho - espacio_icono) / 2)
            izquierda = self.icono.x + espacio_icono
        self.etiqueta.x = izquierda
        self.etiqueta.width = ancho
        self.etiqueta.text_size = (ancho, None)

    def actualizar_color(self, *_):
        pulsado = self.state == "down" and not self.disabled
        rojo, verde, azul, alfa = self.color_accion
        if self.disabled:
            self.etiqueta.disabled_color = GRIS_TEXTO
            if self.icono:
                self.icono.disabled_color = GRIS_TEXTO
        if self.style == "filled":
            self.md_bg_color = BORDE if self.disabled else (
                (rojo * 0.85, verde * 0.85, azul * 0.85, alfa) if pulsado else self.color_accion
            )
        else:
            self.line_color = (*GRIS_TEXTO[:3], 0.42) if self.disabled else self.color_accion
            self.md_bg_color = (rojo, verde, azul, 0.12 if pulsado else 0)


def boton_contorno(texto, color, accion, icono=None):
    """Botón de ancho completo solo con borde (acción secundaria)."""
    return BotonAncho(texto, color, accion, icono)


def boton_enlace(texto, accion):
    """Botón de solo texto, para enlaces como '¿No tienes cuenta? Regístrate'."""
    return MDButton(MDButtonText(text=texto, theme_text_color="Custom", text_color=AZUL),
                    style="text", pos_hint={"center_x": 0.5}, on_release=accion)


# ---------- diálogos ----------

def mostrar_dialogo(titulo, texto, botones=None):
    """
    Abre un MDDialog. `botones` es una lista de (texto, accion); cada botón cierra
    el diálogo y luego ejecuta su accion (o solo cierra si accion es None).
    Por defecto muestra un único botón "ENTENDIDO".
    """
    botones = botones or [("ENTENDIDO", None)]
    referencia = {}  # el diálogo se crea después de los botones

    def crear_al_presionar(accion):
        def al_presionar(*args):
            referencia["dialogo"].dismiss()
            if accion is not None:
                accion()
        return al_presionar

    contenedor = MDDialogButtonContainer(spacing="8dp")
    for texto_boton, accion in botones:
        contenedor.add_widget(MDButton(MDButtonText(text=texto_boton, theme_text_color="Custom", text_color=AZUL), style="text",
                                       on_release=crear_al_presionar(accion)))

    dialogo = MDDialog(MDDialogHeadlineText(text=titulo),
                       MDDialogSupportingText(text=texto),
                       contenedor)
    referencia["dialogo"] = dialogo
    dialogo.open()
    return dialogo


def logo(tamano=64, fuente=LOGO):
    return Image(source=fuente, size_hint=(None, None), size=(dp(tamano), dp(tamano)),
                 pos_hint={"center_x": 0.5, "center_y": 0.5})

def ajustar_ancho(caja):
    """Centra el contenido con un ancho máximo para que se vea bien en pantallas grandes."""
    def ajustar(*args):
        lado = max(dp(16), (caja.width - ANCHO_MAXIMO) / 2)
        caja.padding = (lado, dp(20), lado, dp(20))
    caja.bind(width=ajustar)
    ajustar()

def campo_texto(hint, icono=None, password=False):
    """Campo con contorno e ícono opcional a la izquierda."""
    partes = [MDTextFieldHintText(text=hint)]
    if icono:
        partes.insert(0, MDTextFieldLeadingIcon(icon=icono))
    return MDTextField(*partes,
                       mode="outlined", password=password, multiline=False,
                       theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL)

def visible_en_scroll(control, scroll):
    """Comprueba que el centro del control esté dentro de la zona visible."""
    if control.get_root_window() is None:
        return False
    x, y = control.to_window(*control.center)
    izquierda, abajo = scroll.to_window(*scroll.pos)
    return izquierda < x < izquierda + scroll.width and abajo < y < abajo + scroll.height


def boton_principal(texto, accion, icono=None):
    return BotonAncho(texto, AZUL, accion, icono, relleno=True, ripple_effect=(platform != "android"))
