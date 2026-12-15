from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel, MDIcon
from views.estilos import AZUL, BLANCO, BORDE, GRIS_TEXTO, ALTO_BARRA
from views.componentes import mostrar_dialogo

class Pestana(ButtonBehavior, MDBoxLayout):
    def on_state(self, _, estado):
        self.md_bg_color = BORDE if estado == "down" else BLANCO

class BarraNavegacion(MDBoxLayout):
    def __init__(self, pantalla_actual='', **kwargs):
        super().__init__(size_hint_y=None, height=ALTO_BARRA, md_bg_color=BLANCO,
                         line_color=BORDE, **kwargs)
        for titulo, icono, pantalla in (
            ('Inicio', 'home', 'inicio'), ('Reservas', 'calendar', 'reservas'),
            ('Gestión', 'view-grid', 'gestion'), ('Perfil', 'account', 'perfil'),
        ):
            activa = pantalla == pantalla_actual
            color = AZUL if activa else GRIS_TEXTO
            pestana = Pestana(orientation='vertical', padding=(0, dp(10), 0, dp(8)),
                              spacing=dp(2), on_release=lambda _, d=pantalla: self.navegar(d))
            pestana.add_widget(MDIcon(icon=icono, theme_text_color='Custom', text_color=color,
                                     pos_hint={'center_x': 0.5}))
            pestana.add_widget(MDLabel(text=titulo, halign='center', adaptive_height=True,
                                       font_style='Label', role='small', bold=activa,
                                       theme_text_color='Custom', text_color=color))
            self.add_widget(pestana)

    def navegar(self, pantalla):
        app = MDApp.get_running_app()
        if getattr(app.sesion, "acceso_local", lambda: False)():
            app.root.current = 'offline'
        elif app.establecimiento_actual is None:
            app.root.current = 'mis_establecimientos'
        elif app.root.has_screen(pantalla):
            app.root.current = pantalla
        else:
            mostrar_dialogo('Turtly Admin', 'Esta funcionalidad está en desarrollo.')
