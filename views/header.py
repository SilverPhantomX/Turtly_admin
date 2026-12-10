from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivy.metrics import dp
from views.estilos import AZUL, BLANCO, LOGO_BLANCO, ALTO_BARRA
from views.componentes import logo

class Header(MDBoxLayout):
    def __init__(self, titulo='Turtly Admin', **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = ALTO_BARRA
        self.md_bg_color = AZUL
        self.padding = (dp(12), dp(8))
        self.spacing = dp(12)
        self.add_widget(logo(40, LOGO_BLANCO))
        self.lbl_titulo = MDLabel(text=titulo, bold=True, font_style='Title', role='large',
                                  theme_text_color='Custom', text_color=BLANCO)
        self.add_widget(self.lbl_titulo)

    def cambiar_titulo(self, titulo):
        self.lbl_titulo.text = titulo
