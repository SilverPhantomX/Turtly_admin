from services.lecturas_offline import SIN_COPIA
from services.fechas import mostrar_fecha_hora

from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from requests.exceptions import HTTPError, RequestException

from services.establecimiento_service import obtener_mis_establecimientos
from services.notificacion_service import marcar_leidas, obtener_notificaciones, verificar_respuesta
from services.reserva_service import puede_administrar_reservas
from services.tareas import ejecutar_tarea
from views.componentes import ajustar_ancho, boton_enlace, tarjeta
from views.estilos import AZUL_SUAVE, BLANCO, FONDO, GRIS_ICONO
from views.header import Header


TAMANO_PAGINA = 20


class NotificacionesScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.origen = "inicio"
        self.version = 0
        self.ocupado = False
        self.items = []
        self.hay_mas = False
        self.recarga_pendiente = False

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        header = Header("Notificaciones", mostrar_notificaciones=False)
        header.add_widget(MDIconButton(
            icon="arrow-left", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.volver,
        ), index=len(header.children))
        self.actualizar = MDIconButton(
            icon="refresh", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.cargar,
        )
        header.add_widget(self.actualizar)
        layout.add_widget(header)

        self.scroll = MDScrollView(do_scroll_x=False)
        contenido = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(10))
        ajustar_ancho(contenido)
        self.leer_todas = boton_enlace("Marcar todas como leídas", lambda *_: self.marcar())
        contenido.add_widget(self.leer_todas)
        self.mensaje = MDLabel(adaptive_height=True, halign="center")
        contenido.add_widget(self.mensaje)
        self.lista = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(8))
        contenido.add_widget(self.lista)
        self.mas = boton_enlace("Cargar más", lambda *_: self.cargar(mas=True))
        self.scroll.add_widget(contenido)
        layout.add_widget(self.scroll)
        self.add_widget(layout)
        MDApp.get_running_app().bind(notificaciones_sin_leer=self.actualizar_lectura)

    def on_pre_enter(self, *_):
        self.items = []
        self.hay_mas = False
        self.scroll.scroll_y = 1
        self.cargar()
        MDApp.get_running_app().sondear_notificaciones()

    def on_pre_leave(self, *_):
        self.version += 1
        self.ocupado = False
        self.recarga_pendiente = False
        self.items = []
        self.lista.clear_widgets()

    def volver(self, *_):
        app = MDApp.get_running_app()
        offline = getattr(app.sesion, "acceso_local", lambda: False)()
        self.manager.current = self.origen if app.sesion.esta_activa() or offline else "login"

    def operar(self, tarea, completar):
        if self.ocupado or self.manager.current != self.name:
            return
        app = MDApp.get_running_app()
        sesion, version = app.sesion, self.version
        self.ocupado = True
        self.mensaje.text = "Cargando notificaciones…"
        self.renderizar()

        def consultar():
            try:
                return tarea(sesion), None
            except HTTPError as error:
                codigo = error.response.status_code if error.response is not None else 401
                mensajes = {
                    401: "La sesión no está activa.",
                    403: "Ya no tienes acceso a ese establecimiento.",
                    404: "El aviso o la reserva ya no está disponible.",
                }
                return None, (SIN_COPIA if codigo == 503 and sesion.acceso_local()
                              else mensajes.get(codigo, "No se pudieron cargar las notificaciones."))
            except RequestException:
                return None, "No se pudo conectar con el servidor."

        def finalizar(resultado):
            if version != self.version or self.manager.current != self.name or app.sesion is not sesion:
                return
            self.ocupado = False
            datos, error = resultado
            self.mensaje.text = error or ""
            if error is None:
                completar(datos)
            if self.manager.current == self.name:
                self.renderizar()
                if self.recarga_pendiente:
                    self.recarga_pendiente = False
                    self.cargar()

        ejecutar_tarea(consultar, finalizar, lambda _: finalizar((None, "No se pudieron cargar las notificaciones.")))

    def recibir_aviso(self):
        if self.ocupado:
            self.recarga_pendiente = True
        else:
            self.cargar()

    def cargar(self, *_, mas=False):
        if mas and not self.hay_mas:
            return
        antes_de = self.items[-1]["id_notificacion"] if mas else None

        def completar(pagina):
            self.hay_mas = len(pagina) > TAMANO_PAGINA
            pagina = pagina[:TAMANO_PAGINA]
            self.items = [*self.items, *pagina] if mas else pagina
            if not self.items:
                self.mensaje.text = "No hay notificaciones."

        self.operar(lambda sesion: obtener_notificaciones(sesion, TAMANO_PAGINA + 1, antes_de), completar)

    def marcar(self, id_notificacion=None):
        if not MDApp.get_running_app().sesion.esta_activa():
            return
        def tarea(sesion):
            marcar_leidas(sesion, id_notificacion)
            return obtener_notificaciones(sesion, TAMANO_PAGINA + 1)

        def completar(pagina):
            self.hay_mas = len(pagina) > TAMANO_PAGINA
            self.items = pagina[:TAMANO_PAGINA]
            MDApp.get_running_app().sondear_notificaciones()
            if not self.items:
                self.mensaje.text = "No hay notificaciones."

        self.operar(tarea, completar)

    def ver_reserva(self, aviso):
        id_establecimiento = aviso["id_establecimiento"]

        def tarea(sesion):
            respuesta = verificar_respuesta(obtener_mis_establecimientos(sesion))
            membresia = next(
                (m for m in respuesta.json() if puede_administrar_reservas(m, id_establecimiento)), None,
            )
            if membresia is not None and aviso["fecha_lectura"] is None and sesion.esta_activa():
                marcar_leidas(sesion, aviso["id_notificacion"])
            return membresia

        def completar(membresia):
            if membresia is None:
                self.mensaje.text = "Ya no tienes acceso a ese establecimiento."
                self.items = [n for n in self.items if n["id_establecimiento"] != id_establecimiento]
                return
            app = MDApp.get_running_app()
            app.establecimiento_actual = membresia
            app.sondear_notificaciones()
            detalle = self.manager.get_screen("detalle_reserva")
            detalle.preparar(id_establecimiento, aviso["id_reserva"], pantalla_origen=self.name)
            self.manager.current = detalle.name

        self.operar(tarea, completar)

    def renderizar(self):
        self.actualizar.disabled = self.ocupado
        app = MDApp.get_running_app()
        self.actualizar_lectura(app, app.notificaciones_sin_leer)
        self.mas.disabled = self.ocupado
        self.lista.clear_widgets()
        for aviso in self.items:
            sin_leer = aviso["fecha_lectura"] is None
            est = aviso["establecimiento"] or {}
            fecha = mostrar_fecha_hora(aviso.get("fecha_creacion"), est.get("zona_horaria"), dispositivo=not est)
            contexto = " · ".join(filter(None, (
                est.get("nombre"), fecha, "Sin leer" if sin_leer else "Leída",
            )))
            panel = tarjeta(
                MDLabel(text=aviso["titulo"], bold=True, adaptive_height=True),
                MDLabel(text=aviso["descripcion"], adaptive_height=True),
                MDLabel(text=contexto, adaptive_height=True, font_style="Label", role="small",
                        theme_text_color="Custom", text_color=GRIS_ICONO),
                color=AZUL_SUAVE if sin_leer else BLANCO,
            )
            if sin_leer and app.sesion.esta_activa():
                boton = boton_enlace("Marcar como leída", lambda _, n=aviso: self.marcar(n["id_notificacion"]))
                boton.disabled = self.ocupado
                panel.add_widget(boton)
            if aviso["id_reserva"] is not None:
                boton = boton_enlace("Ver reserva", lambda _, n=aviso: self.ver_reserva(n))
                boton.disabled = self.ocupado
                panel.add_widget(boton)
            self.lista.add_widget(panel)
        if self.hay_mas:
            self.lista.add_widget(self.mas)

    def actualizar_lectura(self, _, cantidad):
        sin_leer = cantidad or any(n["fecha_lectura"] is None for n in self.items)
        self.leer_todas.disabled = self.ocupado or not sin_leer or not MDApp.get_running_app().sesion.esta_activa()
