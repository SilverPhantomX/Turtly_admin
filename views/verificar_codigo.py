import re
from datetime import timezone

from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView

from services.reserva_service import puede_administrar_reservas, verificar_codigo_acceso
from services.tareas import ejecutar_tarea
from views.barra_navegacion import BarraNavegacion
from views.componentes import ajustar_ancho, boton_enlace, boton_principal, campo_texto, tarjeta
from views.estilos import AZUL_SUAVE, BLANCO, FONDO, GRIS_ICONO, GUINDA, VERDE
from views.formato_reservas import fecha_reserva
from services.fechas import mostrar_fecha_hora
from views.header import Header


FORMATO_CODIGO = re.compile(r"[0-9A-Fa-f]{10}")
MENSAJES_HTTP = {
    401: "La sesión no está activa.",
    403: "No tienes permiso para registrar ingresos en este establecimiento.",
    404: "El código de acceso no es válido para este establecimiento.",
    422: "El código debe tener 10 caracteres del 0 al 9 o de la A a la F.",
}
CONFLICTOS_INGRESO = {
    "La reserva no permite el ingreso",
    "El ingreso ya fue registrado",
    "Fuera del horario permitido de ingreso",
}


class VerificarCodigoScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.id_establecimiento = None
        self.version = 0
        self.verificando = False
        self.acceso_denegado = False

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        self.header = Header()
        volver = MDIconButton(
            icon="arrow-left", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.volver,
        )
        self.header.add_widget(volver, index=len(self.header.children))
        layout.add_widget(self.header)

        scroll = MDScrollView(do_scroll_x=False)
        contenido = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(12))
        ajustar_ancho(contenido)
        contenido.add_widget(MDLabel(
            text="Verificar código", bold=True, font_style="Title", role="large", adaptive_height=True,
        ))
        indicacion = MDLabel(
            text="Ingresa los 10 caracteres del código que presentó el cliente.",
            adaptive_height=True, theme_text_color="Custom", text_color=GRIS_ICONO,
        )
        self.campo = campo_texto("Código de acceso", "key-outline")
        self.campo.bind(text=self.al_editar, on_text_validate=self.verificar)
        self.boton_verificar = boton_principal("Verificar y registrar ingreso", self.verificar)
        contenido.add_widget(tarjeta(indicacion, self.campo, self.boton_verificar, color=BLANCO))
        self.resultado = MDBoxLayout(orientation="vertical", adaptive_height=True)
        contenido.add_widget(self.resultado)
        scroll.add_widget(contenido)
        layout.add_widget(scroll)
        layout.add_widget(BarraNavegacion(pantalla_actual="reservas"))
        self.add_widget(layout)

    def on_pre_enter(self, *args):
        membresia = MDApp.get_running_app().establecimiento_actual
        self.acceso_denegado = False
        establecimiento = membresia["establecimiento"] if membresia else {}
        self.id_establecimiento = establecimiento.get("id_establecimiento")
        self.header.cambiar_titulo(establecimiento.get("nombre", "Turtly Admin"))
        self.actualizar_controles()
        if not self.autorizado():
            self.mostrar_mensaje(MENSAJES_HTTP[403], error=True)
        elif self.verificando:
            self.mostrar_mensaje("Verificación en curso…")

    def on_pre_leave(self, *args):
        self.version += 1
        self.id_establecimiento = None
        self.campo.focus = False
        self.campo.text = ""
        self.campo.error = False
        self.resultado.clear_widgets()

    def volver(self, *args):
        self.manager.current = "reservas"

    def autorizado(self):
        return not self.acceso_denegado and puede_administrar_reservas(
            MDApp.get_running_app().establecimiento_actual, self.id_establecimiento,
        )

    def actualizar_controles(self):
        self.campo.disabled = self.verificando or not self.autorizado()
        self.boton_verificar.disabled = self.campo.disabled or not self.campo.text.strip()

    def al_editar(self, *_):
        self.campo.error = False
        self.resultado.clear_widgets()
        self.actualizar_controles()

    def verificar(self, *args):
        if self.manager.current != self.name or self.verificando or not self.autorizado():
            return
        codigo = self.campo.text.strip()
        if not FORMATO_CODIGO.fullmatch(codigo):
            self.campo.error = True
            self.mostrar_mensaje(MENSAJES_HTTP[422], error=True)
            return

        version = self.version
        id_establecimiento = self.id_establecimiento
        sesion = MDApp.get_running_app().sesion
        self.verificando = True
        self.campo.focus = False
        self.actualizar_controles()
        self.mostrar_mensaje("Verificando código…")

        def completar(respuesta, error=False):
            self.verificando = False
            if self.manager.current != self.name:
                return
            self.actualizar_controles()
            if version != self.version or not self.autorizado():
                self.resultado.clear_widgets()
                return
            if error:
                self.mostrar_mensaje(
                    "No se pudo comprobar el resultado. Es posible que el ingreso se haya registrado.",
                    error=True,
                )
                return
            self.procesar_respuesta(respuesta, id_establecimiento)

        ejecutar_tarea(
            tarea=lambda: verificar_codigo_acceso(sesion, id_establecimiento, codigo.upper()),
            al_completar=completar,
            al_error=lambda _: completar(None, error=True),
        )

    def procesar_respuesta(self, respuesta, id_establecimiento):
        estado = respuesta.status_code if respuesta is not None else 401
        if estado == 200:
            self.campo.text = ""
            try:
                datos = respuesta.json()
                if datos["id_establecimiento"] != id_establecimiento:
                    raise ValueError
                id_reserva = int(datos["id_reserva"])
                ingreso = fecha_reserva(datos["fecha_ingreso"], None)
                if ingreso.utcoffset() is None:
                    raise ValueError
            except (AttributeError, KeyError, TypeError, ValueError):
                self.mostrar_mensaje("Ingreso registrado. El servidor no entregó los datos completos.")
                return
            self.mostrar_ingreso(id_reserva, ingreso.astimezone(timezone.utc), id_establecimiento)
            return

        mensaje = MENSAJES_HTTP.get(estado, "No se pudo verificar el código.")
        if estado in (401, 403):
            self.acceso_denegado = True
            self.campo.text = ""
            self.actualizar_controles()
        if estado == 409:
            try:
                datos = respuesta.json()
                detalle = datos.get("detail") if isinstance(datos, dict) else None
                if isinstance(detalle, str) and detalle in CONFLICTOS_INGRESO:
                    mensaje = f"{detalle}."
            except ValueError:
                pass
        elif estado == 429:
            mensaje = "Demasiados intentos. Espera antes de volver a verificar."
            segundos = respuesta.headers.get("Retry-After", "")
            if segundos.isascii() and segundos.isdecimal():
                mensaje = f"Demasiados intentos. Espera {segundos} s antes de volver a verificar."
        self.campo.error = estado in (404, 422)
        self.mostrar_mensaje(mensaje, error=True)

    def mostrar_mensaje(self, texto, error=False):
        self.resultado.clear_widgets()
        mensaje = MDLabel(
            text=texto, adaptive_height=True, theme_text_color="Custom",
            text_color=GUINDA if error else GRIS_ICONO,
        )
        self.resultado.add_widget(tarjeta(mensaje, color=BLANCO))

    def mostrar_ingreso(self, id_reserva, ingreso, id_establecimiento):
        self.resultado.clear_widgets()
        titulo = MDLabel(
            text="Ingreso registrado", bold=True, adaptive_height=True,
            theme_text_color="Custom", text_color=VERDE,
        )
        membresia = MDApp.get_running_app().establecimiento_actual or {}
        zona = membresia.get("establecimiento", {}).get("zona_horaria")
        fecha = mostrar_fecha_hora(ingreso, zona, formato="%d/%m/%Y  ·  %H:%M")
        datos = MDLabel(
            text=f"Reserva #{id_reserva}\n{fecha}",
            adaptive_height=True,
        )

        def abrir_reserva(*args):
            if self.manager.current == self.name and self.autorizado():
                detalle = self.manager.get_screen("detalle_reserva")
                detalle.preparar(id_establecimiento, id_reserva)
                self.manager.current = detalle.name

        self.resultado.add_widget(tarjeta(
            titulo, datos, boton_enlace("Ver reserva", abrir_reserva), color=AZUL_SUAVE,
        ))
