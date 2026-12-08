from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton, MDButtonText
from kivy.metrics import dp

from services.tareas import ejecutar_tarea
from services.establecimiento_service import (
    obtener_mis_establecimientos
)


AZUL = (0.004, 0.337, 0.557, 1)
BLANCO = (1, 1, 1, 1)


class MisEstablecimientosScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.procesando = False

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=BLANCO
        )

        # Header
        header = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL
        )

        header.add_widget(
            MDLabel(
                text="Turtly Admin",
                halign="center",
                bold=True,
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        layout.add_widget(header)

        # Contenido desplazable
        scroll = MDScrollView()

        contenido = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(20),
            spacing=dp(15)
        )

        contenido.add_widget(
            MDLabel(
                text="Mis establecimientos",
                bold=True,
                adaptive_height=True
            )
        )

        contenido.add_widget(
            MDLabel(
                text="Selecciona un establecimiento para administrarlo.",
                adaptive_height=True
            )
        )

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(12)
        )

        contenido.add_widget(self.lista)
        boton_crear = MDButton(
            MDButtonText(text="+ Crear establecimiento"),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_x": 0.5}
        )

        boton_crear.bind(
            on_release=self.abrir_crear_establecimiento
        )

        contenido.add_widget(boton_crear)

        scroll.add_widget(contenido)
        layout.add_widget(scroll)

        self.add_widget(layout)

    def on_pre_enter(self, *args):
        self.cargar_establecimientos()

    def cargar_establecimientos(self):

        if self.procesando:
            return

        self.procesando = True

        self.lista.clear_widgets()

        self.mostrar_mensaje(
            "Cargando establecimientos..."
        )

        app = MDApp.get_running_app()

        ejecutar_tarea(
            tarea=lambda: obtener_mis_establecimientos(
                app.sesion
            ),
            al_completar=self.resultado_establecimientos,
            al_error=self.error_establecimientos
        )

    def resultado_establecimientos(self, respuesta):

        self.procesando = False
        self.lista.clear_widgets()

        if respuesta is None:
            self.mostrar_mensaje(
                "No existe una sesión activa."
            )
            return

        if respuesta.status_code != 200:
            self.mostrar_mensaje(
                "No se pudieron obtener los establecimientos."
            )
            return

        membresias = respuesta.json()

        if not membresias:
            self.mostrar_mensaje(
                "Todavía no administras ningún establecimiento."
            )
            return

        for membresia in membresias:
            self.crear_tarjeta(membresia)

    def crear_tarjeta(self, membresia):

        establecimiento = membresia["establecimiento"]

        tarjeta = MDCard(
            orientation="vertical",
            size_hint_y=None,
            height=dp(175),
            padding=dp(15),
            spacing=dp(8),
            radius=[dp(12)],
            md_bg_color=(0.94, 0.96, 0.98, 1)
        )

        tarjeta.add_widget(
            MDLabel(
                text=establecimiento["nombre"],
                bold=True
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=establecimiento["ciudad"] or
                "Ubicación no registrada"
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"Rol: {membresia['rol'].capitalize()}"
            )
        )

        estado = (
            "Publicado"
            if establecimiento["publicado"]
            else "No publicado"
        )

        tarjeta.add_widget(
            MDLabel(text=f"Estado: {estado}")
        )

        boton = MDButton(
            MDButtonText(
                text="Administrar establecimiento"
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL
        )

        boton.bind(
            on_release=lambda *args, m=membresia:
            self.seleccionar_establecimiento(m)
        )

        tarjeta.add_widget(boton)

        self.lista.add_widget(tarjeta)

    def seleccionar_establecimiento(self, membresia):
    
        app = MDApp.get_running_app()
    
        app.establecimiento_actual = membresia
    
        self.manager.current = "inicio"

    def mostrar_mensaje(self, mensaje):

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                adaptive_height=True
            )
        )

    def error_establecimientos(self, mensaje):

        self.procesando = False
        self.lista.clear_widgets()

        self.mostrar_mensaje(mensaje)
        
    def abrir_crear_establecimiento(self, *args):

        self.manager.current = "crear_establecimiento"