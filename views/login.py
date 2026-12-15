from services.tareas import ejecutar_tarea
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivy.uix.anchorlayout import AnchorLayout
from views.componentes import (logo, tarjeta, campo_texto, boton_principal, boton_enlace,
                               ajustar_ancho, mostrar_dialogo)
from views.estilos import AZUL, BLANCO, FONDO, GRIS_TEXTO


def formulario_acceso(titulo, widgets):

    contenido = MDBoxLayout(
        orientation="vertical",
        adaptive_height=True,
        spacing=dp(16)
    )

    ajustar_ancho(contenido)

    contenido.add_widget(logo(96))

    contenido.add_widget(
        MDLabel(
            text="Turtly Admin",
            halign="center",
            adaptive_height=True,
            bold=True,
            font_style="Headline",
            role="medium",
            theme_text_color="Custom",
            text_color=AZUL
        )
    )

    caja = tarjeta(
        MDLabel(
            text=titulo,
            adaptive_height=True,
            bold=True,
            font_style="Title",
            role="large"
        ),
        *widgets,
        color=BLANCO
    )

    caja.spacing = dp(14)
    contenido.add_widget(caja)

    scroll = MDScrollView(
        do_scroll_x=False,
        do_scroll_y=True
    )

    centro = AnchorLayout(
        anchor_x="center",
        anchor_y="center",
        size_hint=(1, None)
    )

    centro.add_widget(contenido)
    scroll.add_widget(centro)

    def actualizar_altura(*args):
        centro.height = max(
            scroll.height,
            contenido.height
        )

    scroll.bind(height=actualizar_altura)
    contenido.bind(height=actualizar_altura)

    actualizar_altura()

    return scroll


class LoginScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(theme_bg_color="Custom", md_bg_color=FONDO, **kwargs)
        self.procesando = False

        self.campo_correo = campo_texto("Correo", "email-outline")
        self.campo_contrasena = campo_texto("Contraseña", "lock-outline", password=True)

        registro = boton_enlace("Regístrate", lambda x: setattr(self.manager, 'current', 'registro'))
        self.add_widget(formulario_acceso("Iniciar sesión", [
            self.campo_correo,
            self.campo_contrasena,
            boton_principal("Ingresar", self.iniciar_sesion, icono="login"),
            MDLabel(text="¿No tienes cuenta?", halign="center", adaptive_height=True,
                    theme_text_color="Custom", text_color=GRIS_TEXTO),
            registro,
        ]))
        self.caja_acceso = registro.parent
        self.guardados = boton_enlace("Ver establecimientos guardados", self.abrir_guardados)

    def on_pre_enter(self, *_):
        app = MDApp.get_running_app()
        sesion = app.sesion
        if self.guardados.parent:
            self.caja_acceso.remove_widget(self.guardados)
        if not getattr(sesion, "acceso_local", lambda: False)():
            return
        def leer():
            respuesta = sesion.get("/auth/mis-establecimientos")
            return bool(respuesta is not None and respuesta.ok and respuesta.json())
        def mostrar(hay):
            if hay and self.manager.current == self.name and app.sesion is sesion and sesion.acceso_local():
                if not self.guardados.parent:
                    self.caja_acceso.add_widget(self.guardados)
        ejecutar_tarea(leer, mostrar, lambda _: None)

    def abrir_guardados(self, *_):
        app = MDApp.get_running_app()
        if getattr(app.sesion, "acceso_local", lambda: False)() and self.guardados.parent:
            app.root.current = "mis_establecimientos"

    def iniciar_sesion(self, *args):

        if self.procesando:
            return
        
        app = MDApp.get_running_app()
        
        correo = self.campo_correo.text.strip()
        contrasena = self.campo_contrasena.text
        
        if not correo or not contrasena:
            mostrar_dialogo(
                "Error",
                "Debes completar todos los campos."
            )
            
            return
        
        self.procesando = True
        
        ejecutar_tarea(
            tarea=lambda: app.sesion.iniciar(
                correo,
                contrasena
            ),
            al_completar=self.resultado_login,
            al_error=self.error_login
        )
        
    def resultado_login(self, errores):

        self.procesando = False
    
        if errores:
            mostrar_dialogo(
                "Error",
                "\n".join(errores)
            )
            return
    
        self.campo_correo.text = ""
        self.campo_contrasena.text = ""
    
        self.manager.current = "mis_establecimientos"
    
    
    def error_login(self, mensaje):
    
        self.procesando = False
    
        mostrar_dialogo(
            "Error",
            mensaje
        )
