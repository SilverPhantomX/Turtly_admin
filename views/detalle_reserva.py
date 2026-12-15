from datetime import datetime, timedelta, timezone

from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.dialog import (
    MDDialog, MDDialogButtonContainer, MDDialogContentContainer,
    MDDialogHeadlineText, MDDialogSupportingText,
)
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText, MDTextFieldMaxLengthText
from requests.exceptions import RequestException

from services.lecturas_offline import SIN_COPIA
from services.reserva_service import (
    cambiar_estado_reserva, cancelar_reserva, obtener_reserva, puede_administrar_reservas,
)
from services.tareas import ejecutar_tarea
from views.barra_navegacion import BarraNavegacion
from views.componentes import (
    ajustar_ancho, boton_contorno, boton_enlace, boton_principal, chip,
    fila_dato, mostrar_dialogo, tarjeta,
)
from views.estilos import AZUL, BLANCO, BORDE, FONDO, GRIS_ICONO, GUINDA
from views.formato_reservas import COLORES_ESTADO, fecha_reserva, zona_reserva
from services.fechas import mostrar_fecha_hora
from views.header import Header


ACCIONES_RESERVA = {
    "Confirmada": "Confirmar",
    "Rechazada": "Rechazar",
    "Cancelada": "Cancelar",
    "Finalizada": "Finalizar",
    "No asistió": "Marcar inasistencia",
}
ACCIONES_AL_TERMINAR = ("Finalizada", "No asistió")
ACCIONES_ANALITICA = {
    "Confirmada": "confirmar",
    "Rechazada": "rechazar",
    "Cancelada": "cancelar",
    "Finalizada": "finalizar",
    "No asistió": "marcar_inasistencia",
}
MAX_MOTIVO_CANCELACION = 1000


class DetalleReservaScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.reserva_actual = None
        self.pantalla_origen = "reservas"
        self.version_carga = 0
        self.cargando = False
        self.estado_reserva = None
        self.termino_reserva = None
        self.limite_cambios = None
        self.ingreso_registrado = False
        self.hora_recarga = None
        self.cambios_en_curso = set()
        self.dialogo_accion = None

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        self.header = Header()
        volver = MDIconButton(
            icon="arrow-left", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.volver,
        )
        self.header.add_widget(volver, index=len(self.header.children))
        layout.add_widget(self.header)

        self.scroll = MDScrollView(do_scroll_x=False)
        contenido = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(12))
        ajustar_ancho(contenido)
        self.titulo = MDLabel(bold=True, font_style="Title", role="large", adaptive_height=True)
        contenido.add_widget(self.titulo)
        self.datos = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(10))
        contenido.add_widget(self.datos)
        self.scroll.add_widget(contenido)
        layout.add_widget(self.scroll)
        layout.add_widget(BarraNavegacion(pantalla_actual="reservas"))
        self.add_widget(layout)

    def preparar(self, id_establecimiento, id_reserva, pantalla_origen="reservas"):
        self.reserva_actual = id_establecimiento, id_reserva
        self.pantalla_origen = pantalla_origen

    def on_pre_enter(self, *args):
        if self.tiene_permiso_reserva():
            MDApp.get_running_app().analitica.registrar("detalle_reserva_abierto")
        self.titulo.text = "Detalle de reserva"
        self.header.cambiar_titulo("Turtly Admin")
        self.scroll.scroll_y = 1
        self.cargar()

    def on_pre_leave(self, *args):
        Clock.unschedule(self.actualizar_al_cambiar_horario)
        self.version_carga += 1
        self.cargando = False
        self.reserva_actual = None
        self.estado_reserva = None
        self.termino_reserva = None
        if self.dialogo_accion is not None:
            self.dialogo_accion.dismiss()
            self.dialogo_accion = None
        self.datos.clear_widgets()

    def volver(self, *args):
        self.manager.current = self.pantalla_origen

    def cargar(self, *args, aviso=None):
        if self.cargando or self.manager.current != self.name:
            return
        Clock.unschedule(self.actualizar_al_cambiar_horario)

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        if self.reserva_actual is None or membresia is None:
            self.mostrar_mensaje("Selecciona una reserva desde el listado.")
            return

        id_establecimiento, id_reserva = self.reserva_actual
        establecimiento = membresia["establecimiento"]
        if establecimiento["id_establecimiento"] != id_establecimiento:
            self.mostrar_mensaje("Selecciona una reserva del establecimiento actual.")
            return

        self.header.cambiar_titulo(establecimiento["nombre"])
        self.titulo.text = f"Reserva #{id_reserva}"
        self.estado_reserva = None
        self.termino_reserva = None
        if self.reserva_actual in self.cambios_en_curso:
            self.mostrar_mensaje("Actualizando reserva…")
            return
        self.cargando = True
        self.mostrar_mensaje("Cargando detalle…")
        version = self.version_carga
        sesion = app.sesion

        def consultar():
            try:
                respuesta = obtener_reserva(sesion, id_establecimiento, id_reserva)
                if respuesta is not None and respuesta.status_code == 200:
                    return 200, respuesta.json()
                return (respuesta.status_code if respuesta is not None else 401), None
            except ValueError:
                return 200, None
            except RequestException:
                return None, None

        def completar(resultado):
            if version != self.version_carga or self.manager.current != self.name:
                return
            self.cargando = False
            estado, datos = resultado
            if estado == 200:
                if not self.mostrar_respuesta(datos, aviso):
                    self.mostrar_mensaje(
                        "El servidor devolvió un detalle inválido.", reintentar=True, aviso=aviso,
                    )
                return

            mensajes = {
                None: "No se pudo conectar con el servidor.",
                401: "La sesión no está activa.",
                403: "No tienes permiso para consultar esta reserva.",
                404: "La reserva ya no está disponible en este establecimiento.",
            }
            self.mostrar_mensaje(
                SIN_COPIA if estado == 503 and app.sin_conexion() else mensajes.get(estado, "No se pudo cargar el detalle."),
                reintentar=estado not in (401, 403, 404),
                aviso=aviso,
            )

        ejecutar_tarea(
            tarea=consultar,
            al_completar=completar,
            al_error=lambda _: completar((500, None)),
        )

    def actualizar_al_cambiar_horario(self, *args):
        if self.hora_recarga is None:
            return
        espera = (self.hora_recarga - datetime.now(timezone.utc)).total_seconds()
        if espera > 0:
            Clock.schedule_once(self.actualizar_al_cambiar_horario, espera)
        else:
            self.cargar()

    def mostrar_respuesta(self, datos, aviso=None):
        try:
            if (datos["id_establecimiento"], datos["id_reserva"]) != self.reserva_actual:
                return False
            self.mostrar_detalle(datos, aviso)
        except (AttributeError, KeyError, TypeError, ValueError):
            return False
        return True

    def tiene_permiso_reserva(self):
        membresia = MDApp.get_running_app().establecimiento_actual
        return (
            self.reserva_actual is not None
            and puede_administrar_reservas(membresia, self.reserva_actual[0])
        )

    def puede_gestionar(self, estado, destino):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False
        if destino not in ACCIONES_RESERVA or not self.tiene_permiso_reserva():
            return False
        ahora = datetime.now(timezone.utc)
        if destino in ACCIONES_AL_TERMINAR:
            return (
                estado == "Confirmada"
                and self.termino_reserva is not None
                and self.termino_reserva <= ahora
                and (destino != "No asistió" or not self.ingreso_registrado)
            )
        if self.limite_cambios is None or self.limite_cambios <= ahora:
            return False
        if destino == "Cancelada":
            return estado == "Confirmada" and not self.ingreso_registrado
        return estado == "Pendiente"

    def solicitar_cambio(self, estado):
        if (self.manager.current != self.name
                or not self.puede_gestionar(self.estado_reserva, estado)
                or self.reserva_actual in self.cambios_en_curso
                or self.dialogo_accion is not None):
            return

        version = self.version_carga
        if estado == "Cancelada":
            self.abrir_dialogo_cancelacion(version)
            return

        accion = ACCIONES_RESERVA[estado]
        titulo = f"{accion} reserva"
        pregunta = f"¿Quieres {accion.lower()} la reserva #{self.reserva_actual[1]}?"
        boton = accion
        if estado == "No asistió":
            titulo = accion
            pregunta = f"¿Quieres registrar la inasistencia en la reserva #{self.reserva_actual[1]}?"
            boton = "Marcar"
        self.dialogo_accion = mostrar_dialogo(
            titulo,
            pregunta,
            [("Volver", None), (boton, lambda: self.enviar_cambio(estado, version))],
        )
        self.dialogo_accion.bind(on_dismiss=self.cerrar_dialogo_accion)

    def abrir_dialogo_cancelacion(self, version):
        campo = MDTextField(
            MDTextFieldHintText(text="Motivo (opcional)"),
            MDTextFieldMaxLengthText(max_text_length=MAX_MOTIVO_CANCELACION),
            mode="outlined", multiline=True, max_height=dp(104),
            theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
        )

        def confirmar(*args):
            if len(campo.text) > MAX_MOTIVO_CANCELACION:
                return
            dialogo.dismiss()
            self.enviar_cambio("Cancelada", version, campo.text.strip() or None)

        cancelar = boton_contorno("Cancelar reserva", GUINDA, confirmar)
        campo.bind(text=lambda _, texto: setattr(cancelar, "disabled", len(texto) > MAX_MOTIVO_CANCELACION))
        dialogo = MDDialog(
            MDDialogHeadlineText(text="Cancelar reserva"),
            MDDialogSupportingText(text=f"¿Quieres cancelar la reserva #{self.reserva_actual[1]}?"),
            MDDialogContentContainer(campo, padding=(0, 0, 0, dp(20))),
            MDDialogButtonContainer(
                boton_enlace("Volver", lambda *_: dialogo.dismiss()), cancelar, spacing=dp(8),
            ),
        )
        self.dialogo_accion = dialogo
        dialogo.bind(on_dismiss=self.cerrar_dialogo_accion)
        dialogo.open()

    def cerrar_dialogo_accion(self, dialogo):
        if self.dialogo_accion is dialogo:
            self.dialogo_accion = None

    def enviar_cambio(self, estado, version, motivo=None):
        if (version != self.version_carga
                or self.manager.current != self.name
                or not self.puede_gestionar(self.estado_reserva, estado)):
            return

        reserva = self.reserva_actual
        if reserva in self.cambios_en_curso:
            return
        Clock.unschedule(self.actualizar_al_cambiar_horario)
        self.cambios_en_curso.add(reserva)
        self.estado_reserva = None
        self.mostrar_mensaje("Actualizando reserva…")
        app = MDApp.get_running_app()
        sesion = app.sesion
        intento = app.analitica.iniciar_intento(ACCIONES_ANALITICA[estado])

        def enviar():
            if estado == "Cancelada":
                return cancelar_reserva(sesion, *reserva, motivo)
            return cambiar_estado_reserva(sesion, *reserva, estado)

        def completar(respuesta, error=None):
            codigo = respuesta.status_code if respuesta is not None else (None if error else 401)
            desenlace = {
                200: "confirmado",
                401: "sesion_expirada",
                403: "sin_permiso",
                404: "rechazado",
                409: "rechazado",
                422: "rechazado",
            }.get(codigo, "sin_confirmar")
            app.analitica.terminar_intento(intento, desenlace)
            self.cambios_en_curso.discard(reserva)
            if self.manager.current != self.name or self.reserva_actual != reserva:
                return
            if version != self.version_carga:
                self.cargar()
                return
            self.resultado_cambio(estado, respuesta, error)

        ejecutar_tarea(
            tarea=enviar,
            al_completar=completar,
            al_error=lambda mensaje: completar(None, mensaje),
        )

    def resultado_cambio(self, estado, respuesta, error):
        if error:
            self.cargar(aviso="No se pudo verificar el cambio. Revisa el estado actual antes de volver a intentar.")
            return

        codigo = respuesta.status_code if respuesta is not None else 401
        if codigo == 200:
            aviso = "Inasistencia registrada." if estado == "No asistió" else f"Reserva {estado.lower()}."
            try:
                datos = respuesta.json()
            except ValueError:
                datos = None
            if isinstance(datos, dict) and datos.get("estado") == estado and self.mostrar_respuesta(datos, aviso):
                return
            self.cargar(aviso=aviso)
            return

        if codigo in (401, 403):
            mensaje = "La sesión no está activa." if codigo == 401 else "No tienes permiso para modificar esta reserva."
            self.mostrar_mensaje(mensaje)
            return

        aviso = "No se pudo actualizar la reserva."
        if codigo in (404, 409, 422):
            try:
                datos = respuesta.json()
                detalle = datos.get("detail") if isinstance(datos, dict) else None
                if isinstance(detalle, str) and detalle:
                    aviso = detalle
            except ValueError:
                pass
        self.cargar(aviso=aviso)

    def mostrar_mensaje(self, texto, reintentar=False, aviso=None):
        self.datos.clear_widgets()
        mensaje = MDLabel(text=texto, adaptive_height=True, halign="center")
        mensaje_tarjeta = tarjeta(mensaje, color=BLANCO)
        if reintentar:
            mensaje_tarjeta.add_widget(boton_enlace("Reintentar", self.cargar))
        if aviso:
            self.datos.add_widget(tarjeta(MDLabel(text=aviso, adaptive_height=True)))
        self.datos.add_widget(mensaje_tarjeta)

    def mostrar_detalle(self, reserva, aviso=None):
        establecimiento = reserva["establecimiento"]
        usuario = reserva.get("usuario") or {}
        servicio = reserva["servicio"]
        recurso = reserva["recurso"]
        estado = reserva["estado"]
        zona = zona_reserva(reserva)
        ahora = datetime.now(timezone.utc)
        inicio = fecha_reserva(reserva["fecha_inicio"], None)
        termino = fecha_reserva(reserva["fecha_termino"], None)
        self.limite_cambios = inicio if inicio.utcoffset() is not None else None
        self.termino_reserva = termino if termino.utcoffset() is not None else None
        if estado == "Pendiente" and reserva.get("fecha_expiracion") and self.limite_cambios is not None:
            expiracion = fecha_reserva(reserva["fecha_expiracion"], None)
            if expiracion.utcoffset() is not None:
                self.limite_cambios = min(inicio, expiracion)
        self.ingreso_registrado = bool(reserva.get("fecha_ingreso"))

        def fecha(valor):
            return mostrar_fecha_hora(valor, zona, formato="%d/%m/%Y  ·  %H:%M")

        resumen = [
            self.fila("calendar-start", "Inicio", fecha(reserva["fecha_inicio"])),
            self.fila("calendar-end", "Término", fecha(reserva["fecha_termino"])),
            self.fila("account-group-outline", "Cantidad de personas", reserva["cantidad_personas"]),
            self.fila("cash", "Precio", f'{reserva["precio"]} {reserva["moneda"]}'),
        ]
        if reserva.get("codigo_acceso") and not self.ingreso_registrado:
            resumen.append(self.fila("key-outline", "Código de acceso", reserva["codigo_acceso"]))

        lugar = [
            self.fila("office-building-outline", "Establecimiento", establecimiento["nombre"]),
            self.fila("calendar-check-outline", "Servicio", servicio["nombre"]),
            self.fila("view-grid-outline", "Recurso", recurso["nombre"]),
            self.fila("information-outline", "Tipo de recurso", recurso["tipo"]),
            self.fila("account-group-outline", "Capacidad del recurso", recurso["capacidad"]),
        ]
        ubicacion = ", ".join(filter(None, (establecimiento["direccion"], establecimiento["ciudad"])))
        if ubicacion:
            lugar.insert(1, self.fila("map-marker-outline", "Ubicación", ubicacion))

        fechas = (
            ("fecha_registro", "Registrada"),
            ("fecha_confirmacion", "Confirmada"),
            ("fecha_ingreso", "Ingreso registrado"),
            ("fecha_cancelacion", "Cancelada"),
            ("fecha_expiracion", "Vencimiento previsto"),
            ("fecha_expirada", "Expirada"),
        )
        historial = [
            self.fila("clock-outline", titulo, fecha(reserva[campo]))
            for campo, titulo in fechas if reserva.get(campo)
        ]
        if reserva.get("motivo_cancelacion"):
            historial.append(self.fila("note-text-outline", "Motivo de cancelación", reserva["motivo_cancelacion"]))

        estado_fila = MDBoxLayout(adaptive_height=True)
        estado_fila.add_widget(chip(estado, COLORES_ESTADO.get(estado, GRIS_ICONO)))
        encabezado = [estado_fila]
        if aviso:
            encabezado.append(MDLabel(text=aviso, adaptive_height=True))
        if self.puede_gestionar(estado, "Confirmada"):
            acciones = MDBoxLayout(adaptive_height=True, spacing=dp(8))
            acciones.add_widget(boton_contorno("Rechazar", GUINDA, lambda *_: self.solicitar_cambio("Rechazada")))
            acciones.add_widget(boton_principal("Confirmar", lambda *_: self.solicitar_cambio("Confirmada")))
            encabezado.append(acciones)
        if self.puede_gestionar(estado, "Finalizada"):
            encabezado.append(boton_principal("Finalizar", lambda *_: self.solicitar_cambio("Finalizada")))
        if self.puede_gestionar(estado, "No asistió"):
            encabezado.append(boton_contorno(
                "Marcar inasistencia", GUINDA, lambda *_: self.solicitar_cambio("No asistió"),
            ))
        if self.puede_gestionar(estado, "Cancelada"):
            encabezado.append(
                boton_contorno("Cancelar reserva", GUINDA, lambda *_: self.solicitar_cambio("Cancelada"))
            )
        inicio_acceso = None
        if estado == "Confirmada" and reserva.get("codigo_acceso") and not self.ingreso_registrado and (
            self.limite_cambios is not None and self.termino_reserva is not None and self.tiene_permiso_reserva()
        ):
            inicio_acceso = inicio.astimezone(timezone.utc) - timedelta(minutes=15)
            if inicio_acceso <= ahora < self.termino_reserva:
                encabezado.append(boton_contorno(
                    "Verificar acceso", AZUL, lambda *_: setattr(self.manager, "current", "verificar_codigo"),
                ))
        secciones = (
            tarjeta(*encabezado, *resumen, color=BLANCO),
            self.seccion("Cliente",
                         self.fila("account-outline", "Nombre", usuario.get("nombre", "Dato privado")),
                         self.fila("email-outline", "Correo", usuario.get("correo", "—"))),
            self.seccion("Servicio y recurso", *lugar),
            self.seccion("Motivo y observaciones",
                         self.fila("text-box-outline", "Motivo", reserva.get("motivo") or "Sin motivo indicado"),
                         self.fila("note-text-outline", "Observaciones",
                                   reserva.get("observaciones") or "Sin observaciones")),
            self.seccion("Historial", *historial),
        )
        self.datos.clear_widgets()
        for seccion in secciones:
            self.datos.add_widget(seccion)
        self.estado_reserva = estado
        self.hora_recarga = None
        if estado in ("Pendiente", "Confirmada") and self.tiene_permiso_reserva():
            momentos = (self.limite_cambios, inicio_acceso,
                        self.termino_reserva if estado == "Confirmada" else None)
            self.hora_recarga = min((momento for momento in momentos if momento and momento > ahora), default=None)
            if self.hora_recarga is not None:
                self.actualizar_al_cambiar_horario()

    @staticmethod
    def fila(icono, titulo, valor):
        return fila_dato(icono, titulo, MDLabel(text=str(valor), adaptive_height=True,
                                               font_style="Body", role="medium"))

    @staticmethod
    def seccion(titulo, *filas):
        return tarjeta(MDLabel(text=titulo, bold=True, adaptive_height=True,
                               font_style="Title", role="medium"), *filas, color=BLANCO)
