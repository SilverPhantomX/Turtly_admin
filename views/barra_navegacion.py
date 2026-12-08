from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonIcon, MDButtonText
from kivymd.uix.anchorlayout import MDAnchorLayout
from kivy.metrics import dp
from views.header import AZUL, BLANCO
from views.componentes import mostrar_dialogo


class BarraNavegacion(MDBoxLayout):
    def __init__(self, pantalla_actual='', **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = dp(70)
        self.md_bg_color = AZUL
        for titulo, icono, pantalla in (
            ('Inicio', 'home', 'inicio'),
            ('Reservas', 'calendar', 'reservas'),
            ('Gestión', 'view-grid', 'gestion'),
            ('Perfil', 'account', 'perfil'),
        ):
            color = BLANCO if pantalla == pantalla_actual else (0.65, 0.78, 0.88, 1)
            columna = MDBoxLayout(orientation='vertical', padding=[0, dp(2), 0, dp(2)])
            zona = MDAnchorLayout(anchor_x='center', anchor_y='center')
            boton = MDButton(MDButtonIcon(icon=icono, theme_icon_color='Custom', icon_color=color),
                             style='text')
            boton.bind(on_release=lambda *args, destino=pantalla: self.navegar(destino))
            zona.add_widget(boton)
            columna.add_widget(zona)
            zona_texto = MDAnchorLayout(anchor_x='center', anchor_y='center', size_hint_y=None, height=dp(28))
            etiqueta = MDButton(MDButtonText(text=titulo, theme_text_color='Custom', text_color=color), style='text')
            etiqueta.bind(on_release=lambda *args, destino=pantalla: self.navegar(destino))
            zona_texto.add_widget(etiqueta)
            columna.add_widget(zona_texto)
            self.add_widget(columna)

    def navegar(self, pantalla):
        app = MDApp.get_running_app()
        if app.establecimiento_actual is None:
            app.root.current = 'mis_establecimientos'
        elif app.root.has_screen(pantalla):
            app.root.current = pantalla
        else:
            mostrar_dialogo('Turtly Admin', 'Esta funcionalidad está en desarrollo.')
