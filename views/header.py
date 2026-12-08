from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivy.metrics import dp

AZUL = (0.004, 0.337, 0.557, 1)
BLANCO = (1, 1, 1, 1)


class Header(MDBoxLayout):
    def __init__(self, titulo='Turtly Admin', **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = dp(70)
        self.md_bg_color = AZUL
        self.lbl_titulo = MDLabel(text=titulo, halign='center', bold=True,
                                  theme_text_color='Custom', text_color=BLANCO)
        self.add_widget(self.lbl_titulo)

    def cambiar_titulo(self, titulo):
        self.lbl_titulo.text = titulo
