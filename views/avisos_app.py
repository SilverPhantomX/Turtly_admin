from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from requests.exceptions import HTTPError

from services.notificacion_service import consultar_resumen
from services.tareas import ejecutar_tarea
from views.estilos import BLANCO, GRIS_ICONO


class AvisosApp:
    INTERVALO = 15
    PANTALLAS_PUBLICAS = {"carga", "login", "registro"}

    def __init__(self, app):
        self.app = app
        self.evento = None
        self.ambito = None
        self.ultima = None
        self.pendiente = None
        self.repetir = False
        self.aviso = None
        self.expiracion_aviso = None

    def reanudar(self):
        if self.evento is None:
            self.evento = Clock.schedule_interval(self.sondear, self.INTERVALO)
        self.sondear()

    def pausar(self):
        if self.evento is not None:
            self.evento.cancel()
            self.evento = None
        self.pendiente = None
        self.repetir = False
        self.cerrar_aviso()

    def cerrar_aviso(self, *_):
        if self.expiracion_aviso is not None:
            self.expiracion_aviso.cancel()
            self.expiracion_aviso = None
        if self.aviso is not None:
            self.app.root.unbind(pos=self.posicionar_aviso, size=self.posicionar_aviso)
            Window.remove_widget(self.aviso)
        self.aviso = None

    def posicionar_aviso(self, *_):
        raiz = self.app.root
        self.aviso.width = raiz.width * 0.9
        self.aviso.center_x = raiz.center_x
        self.aviso.y = raiz.y + dp(72)

    def mostrar_aviso(self):
        self.cerrar_aviso()
        self.aviso = MDBoxLayout(
            size_hint=(None, None), height=dp(48),
            md_bg_color=GRIS_ICONO, radius=[dp(8)],
        )
        self.aviso.add_widget(MDLabel(
            text="Tienes una nueva notificación", halign="center",
            theme_text_color="Custom", text_color=BLANCO,
        ))
        Window.add_widget(self.aviso)
        self.posicionar_aviso()
        self.app.root.bind(pos=self.posicionar_aviso, size=self.posicionar_aviso)
        self.expiracion_aviso = Clock.schedule_once(self.cerrar_aviso, 4)

    def cambiar_pantalla(self, _, pantalla):
        if pantalla in self.PANTALLAS_PUBLICAS:
            self.reiniciar(None)
        elif self.ambito is None:
            self.sondear()

    def reiniciar(self, ambito):
        self.ambito = ambito
        self.ultima = None
        self.pendiente = None
        self.repetir = False
        self.app.notificaciones_sin_leer = 0
        self.cerrar_aviso()

    def sondear(self, *_):
        app = self.app
        sesion = app.sesion
        if self.evento is None or app.cerrando_sesion or app.root.current in self.PANTALLAS_PUBLICAS:
            return
        if not sesion.esta_activa():
            self.reiniciar(None)
            return
        ambito = sesion, sesion.usuario["id_usuario"]
        if self.ambito != ambito:
            self.reiniciar(ambito)
        if self.pendiente is not None:
            self.repetir = True
            return
        consulta = object()
        self.pendiente = consulta

        def obtener():
            try:
                return consultar_resumen(sesion), False
            except HTTPError as error:
                return None, error.response is None or error.response.status_code == 401

        def completar(resultado):
            if self.pendiente is not consulta:
                return
            self.pendiente = None
            if app.sesion is not sesion or not sesion.esta_activa() or sesion.usuario["id_usuario"] != ambito[1]:
                self.reiniciar(None)
                return
            resumen, sin_sesion = resultado
            if sin_sesion:
                self.reiniciar(None)
                return
            if resumen is not None:
                nueva = resumen["ultima_id"]
                aumento = resumen["sin_leer"] > app.notificaciones_sin_leer
                app.notificaciones_sin_leer = resumen["sin_leer"]
                if self.ultima is not None and (nueva > self.ultima or aumento):
                    if app.root.current == "notificaciones":
                        app.root.current_screen.recibir_aviso()
                    else:
                        self.mostrar_aviso()
                self.ultima = max(self.ultima or 0, nueva)
            if self.repetir:
                self.repetir = False
                self.sondear()

        ejecutar_tarea(obtener, completar, lambda _: completar((None, False)))
