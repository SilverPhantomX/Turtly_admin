from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton, MDButtonText
from kivy.metrics import dp

from views.header import Header
from views.barra_navegacion import BarraNavegacion
from views.componentes import boton_enlace, mostrar_dialogo

from services.tareas import ejecutar_tarea


# Color principal definido en views.estilos.

ROJO = (0.75, 0.15, 0.15, 1)


class PerfilScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.procesando = False

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        layout.add_widget(Header("Mi perfil"))

        scroll = MDScrollView()

        contenido = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(20),
            spacing=dp(15)
        )

        # Información personal
        contenido.add_widget(
            self.crear_titulo("Información personal")
        )

        tarjeta_usuario = self.crear_tarjeta()

        self.lbl_nombre = self.crear_label()
        self.lbl_correo = self.crear_label()
        self.lbl_fecha_registro = self.crear_label()

        tarjeta_usuario.add_widget(self.lbl_nombre)
        tarjeta_usuario.add_widget(self.lbl_correo)
        tarjeta_usuario.add_widget(self.lbl_fecha_registro)

        contenido.add_widget(tarjeta_usuario)

        # Información administrativa
        contenido.add_widget(
            self.crear_titulo("Establecimiento actual")
        )

        tarjeta_establecimiento = self.crear_tarjeta()

        self.lbl_establecimiento = self.crear_label()
        self.lbl_rol = self.crear_label()
        self.lbl_estado = self.crear_label()

        tarjeta_establecimiento.add_widget(
            self.lbl_establecimiento
        )

        tarjeta_establecimiento.add_widget(self.lbl_rol)
        tarjeta_establecimiento.add_widget(self.lbl_estado)

        contenido.add_widget(tarjeta_establecimiento)

        # Cambiar establecimiento
        self.boton_cambiar = MDButton(
            MDButtonText(text="Cambiar establecimiento"),
            style="outlined",
            pos_hint={"center_x": 0.5}
        )

        self.boton_cambiar.bind(
            on_release=self.cambiar_establecimiento
        )

        contenido.add_widget(self.boton_cambiar)
        contenido.add_widget(boton_enlace("Diagnóstico", self.abrir_diagnostico))

        # Cerrar sesión
        self.boton_cerrar = MDButton(
            MDButtonText(text="Cerrar sesión"),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=ROJO,
            pos_hint={"center_x": 0.5}
        )

        self.boton_cerrar.bind(
            on_release=self.cerrar_sesion
        )

        contenido.add_widget(self.boton_cerrar)

        scroll.add_widget(contenido)
        layout.add_widget(scroll)

        layout.add_widget(
            BarraNavegacion(pantalla_actual="perfil")
        )

        self.add_widget(layout)

    def abrir_diagnostico(self, *args):
        if MDApp.get_running_app().sesion.esta_activa():
            self.manager.current = "diagnostico"

    def crear_titulo(self, texto):

        return MDLabel(
            text=texto,
            bold=True,
            adaptive_height=True
        )

    def crear_label(self):

        return MDLabel(
            text="",
            adaptive_height=True
        )

    def crear_tarjeta(self):

        return MDCard(theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(150),
            padding=dp(15),
            spacing=dp(12),
            radius=[dp(12)],
            md_bg_color=AZUL_SUAVE
        )

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        usuario = app.sesion.usuario or {}
        membresia = app.establecimiento_actual or {}
        establecimiento = membresia.get("establecimiento", {})

        self.lbl_nombre.text = (
            f"Nombre: {usuario.get('nombre', '')}"
        )

        self.lbl_correo.text = (
            f"Correo: {usuario.get('correo', '')}"
        )

        fecha = usuario.get("fecha_registro") or ""

        self.lbl_fecha_registro.text = (
            f"Fecha de registro: {fecha[:10]}"
        )

        self.lbl_establecimiento.text = (
            f"Nombre: {establecimiento.get('nombre', '')}"
        )

        self.lbl_rol.text = (
            f"Rol: {membresia.get('rol', '').capitalize()}"
        )

        self.lbl_estado.text = (
            "Estado: Publicado"
            if establecimiento.get("publicado")
            else "Estado: No publicado"
        )

    def cambiar_establecimiento(self, *args):

        if self.procesando:
            return

        app = MDApp.get_running_app()

        app.establecimiento_actual = None

        self.manager.current = "mis_establecimientos"

    def cerrar_sesion(self, *args):

        if self.procesando:
            return

        app = MDApp.get_running_app()

        self.cambiar_estado(True)

        ejecutar_tarea(
            tarea=app.sesion.cerrar,
            al_completar=self.resultado_cierre,
            al_error=self.error_cierre
        )

    def cambiar_estado(self, procesando):

        self.procesando = procesando
        self.boton_cerrar.disabled = procesando
        self.boton_cambiar.disabled = procesando

    def resultado_cierre(self, errores):

        self.cambiar_estado(False)

        if errores:
            mostrar_dialogo(
                "Error",
                "\n".join(errores)
            )
            return

        app = MDApp.get_running_app()

        app.establecimiento_actual = None

        self.manager.current = "login"

    def error_cierre(self, mensaje):

        self.cambiar_estado(False)

        mostrar_dialogo("Error", mensaje)
