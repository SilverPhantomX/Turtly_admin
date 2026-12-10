from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton, MDButtonText, MDButtonIcon
from kivy.metrics import dp

from services.personal_service import puede_consultar_personal
from views.header import Header
from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo


# Color principal definido en views.estilos.

class GestionScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        layout.add_widget(Header("Gestión"))

        scroll = MDScrollView()

        contenido = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(20),
            spacing=dp(15)
        )

        self.lbl_establecimiento = MDLabel(
            text="",
            bold=True,
            adaptive_height=True
        )

        contenido.add_widget(self.lbl_establecimiento)

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(10)
        )

        contenido.add_widget(self.lista)

        scroll.add_widget(contenido)
        layout.add_widget(scroll)

        layout.add_widget(
            BarraNavegacion(pantalla_actual="gestion")
        )

        self.add_widget(layout)

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        self.lista.clear_widgets()

        if membresia is None:
            return

        establecimiento = membresia["establecimiento"]
        rol = membresia["rol"]

        self.lbl_establecimiento.text = establecimiento["nombre"]

        puede_editar = rol in ["propietario", "administrador"]

        # Información general
        if puede_editar:

            self.crear_seccion("Establecimiento")

            self.crear_opcion(
                "Información general",
                "store",
                "editar_establecimiento"
            )

            self.crear_opcion(
                "Configuración",
                "cog",
                "configuracion"
            )

            self.crear_opcion(
                "Imágenes",
                "image-multiple",
                "imagenes"
            )
            self.crear_opcion(
                "Publicación",
                "earth",
                "publicacion"
            )

        # Recursos y servicios
        self.crear_seccion("Recursos y servicios")

        self.crear_opcion(
            "Recursos",
            "door-open",
            "recursos"
        )

        self.crear_opcion(
            "Servicios",
            "clipboard-list",
            "servicios"
        )

        if puede_editar:

            self.crear_opcion(
                "Asociaciones",
                "link-variant",
                "asociaciones"
            )

        # Disponibilidad
        self.crear_seccion("Disponibilidad")

        self.crear_opcion(
            "Horarios",
            "clock-outline",
            "horarios"
        )

        self.crear_opcion(
            "Bloqueos",
            "calendar-remove",
            "bloqueos"
        )

        if puede_consultar_personal(membresia):
            self.crear_seccion("Equipo de trabajo")
            self.crear_opcion("Personal", "account-group", "personal")

    def crear_seccion(self, titulo):

        self.lista.add_widget(
            MDLabel(
                text=titulo,
                bold=True,
                adaptive_height=True
            )
        )

    def crear_opcion(self, titulo, icono, pantalla):

        tarjeta = MDCard(theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(55),
            padding=dp(5),
            radius=[dp(10)],
            md_bg_color=AZUL_SUAVE
        )

        boton = MDButton(
            MDButtonIcon(icon=icono, theme_icon_color="Custom", icon_color=AZUL),
            MDButtonText(text=titulo, theme_text_color="Custom", text_color=AZUL),
            style="text",
            pos_hint={"center_y": 0.5}
        )

        boton.bind(
            on_release=lambda *args:
                self.navegar(pantalla)
        )

        tarjeta.add_widget(boton)

        self.lista.add_widget(tarjeta)

    def navegar(self, pantalla):

        if self.manager.has_screen(pantalla):

            self.manager.current = pantalla

        else:

            mostrar_dialogo(
                "Turtly Admin",
                "Esta funcionalidad está en desarrollo."
            )
