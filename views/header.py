from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonIcon, MDButtonText
from kivymd.uix.label import MDLabel
from kivymd.app import MDApp
from kivy.metrics import dp
from views.estilos import AZUL, BLANCO, LOGO_BLANCO, ALTO_BARRA
from views.componentes import logo


class TituloEncabezado(MDLabel):
    def __init__(self, **kwargs):
        super().__init__(shorten=True, shorten_from="right", max_lines=1, valign="middle", **kwargs)
        self.bind(size=self.ajustar_texto)
        self.ajustar_texto(self, self.size)

    def ajustar_texto(self, _, size):
        self.text_size = size


class CampanaNotificaciones(MDButton):
    def __init__(self, **kwargs):
        app = MDApp.get_running_app()
        self.contador = MDButtonText(text="", theme_text_color="Custom", text_color=BLANCO)
        self.icono = MDButtonIcon(icon="bell-outline", theme_icon_color="Custom", icon_color=BLANCO)
        super().__init__(
            self.icono, self.contador, style="text", pos_hint={"center_y": 0.5},
            theme_width="Custom", theme_height="Custom", size_hint=(None, None),
            size=(dp(68), dp(48)),
            on_release=lambda *_: app.abrir_notificaciones(), **kwargs,
        )
        app.bind(notificaciones_sin_leer=self.actualizar_contador)
        self.actualizar_contador(app, app.notificaciones_sin_leer)

    def actualizar_contador(self, _, cantidad):
        self.contador.text = "99+" if cantidad > 99 else str(cantidad) if cantidad else ""
        self.icono.icon = "bell" if cantidad else "bell-outline"


class Header(MDBoxLayout):
    def __init__(self, titulo='Turtly Admin', mostrar_notificaciones=True, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = ALTO_BARRA
        self.md_bg_color = AZUL
        self.padding = (dp(12), dp(8))
        self.spacing = dp(12)
        self.add_widget(logo(40, LOGO_BLANCO))
        self.lbl_titulo = TituloEncabezado(text=titulo, bold=True, font_style='Title', role='large',
                                           theme_text_color='Custom', text_color=BLANCO)
        self.add_widget(self.lbl_titulo)
        if mostrar_notificaciones:
            self.add_widget(CampanaNotificaciones())

    def cambiar_titulo(self, titulo):
        self.lbl_titulo.text = titulo
