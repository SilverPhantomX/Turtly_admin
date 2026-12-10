from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.button import (
    MDButton,
    MDButtonText,
    MDIconButton
)
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.pickers import MDModalDatePicker
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)

from kivy.metrics import dp

from views.componentes import mostrar_dialogo

from services.tareas import ejecutar_tarea
from services.recurso_service import obtener_recursos
from services.bloqueo_service import crear_bloqueo
from services.establecimiento_service import (
    obtener_establecimiento_admin
)


# Color principal definido en views.estilos.

class FormularioBloqueoScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.recursos = []
        self.recurso_actual = None

        self.alcance = "recurso"

        self.zona_horaria = None
        self.fecha_inicio = None
        self.fecha_termino = None

        self.cargando = False
        self.procesando = False
        self.version_carga = 0

        self.menu = None
        self.calendario = None
        self.dialogo = None

        self.botones_alcance = {}

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # =====================================
        # ENCABEZADO
        # =====================================

        header = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL
        )

        self.boton_volver = MDIconButton(
            icon="arrow-left",
            theme_icon_color="Custom",
            icon_color=BLANCO,
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5}
        )

        self.boton_volver.bind(
            on_release=self.volver
        )

        header.add_widget(self.boton_volver)

        titulos = MDBoxLayout(
            orientation="vertical"
        )

        self.lbl_establecimiento = MDLabel(
            text="",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        titulos.add_widget(
            self.lbl_establecimiento
        )

        titulos.add_widget(
            MDLabel(
                text="Nuevo bloqueo",
                bold=True,
                halign="center",
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        header.add_widget(titulos)

        header.add_widget(
            MDBoxLayout(
                size_hint_x=None,
                width=dp(40)
            )
        )

        layout.add_widget(header)

        # =====================================
        # CONTENIDO
        # =====================================

        scroll = MDScrollView(
            do_scroll_x=False,
            bar_width=dp(4)
        )

        contenido = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(12),
            spacing=dp(12)
        )

        contenido.add_widget(
            MDLabel(
                text="Alcance del bloqueo",
                bold=True,
                size_hint_y=None,
                height=dp(28)
            )
        )

        # =====================================
        # ALCANCE
        # =====================================

        fila_alcance = MDBoxLayout(
            size_hint_y=None,
            height=dp(42),
            spacing=dp(6)
        )

        opciones = [
            ("Recurso", "recurso"),
            ("Establecimiento", "establecimiento")
        ]

        for titulo, alcance in opciones:

            seleccionado = alcance == self.alcance

            texto = MDButtonText(
                text=titulo,
                theme_text_color="Custom",
                text_color=BLANCO if seleccionado else AZUL
            )

            boton = MDButton(
                texto,
                style="filled",
                theme_bg_color="Custom",
                md_bg_color=AZUL if seleccionado else BLANCO,
                theme_line_color="Custom",
                line_color=AZUL
            )

            boton.bind(
                on_release=lambda *args, a=alcance:
                    self.cambiar_alcance(a)
            )

            self.botones_alcance[alcance] = (
                boton,
                texto
            )

            fila_alcance.add_widget(boton)

        contenido.add_widget(fila_alcance)

        # =====================================
        # SELECTOR DE RECURSO
        # =====================================

        self.contenedor_recursos = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(110),
            spacing=dp(8)
        )

        self.buscador = self.crear_campo(
            "Buscar recurso"
        )

        self.contenedor_recursos.add_widget(
            self.buscador
        )

        self.texto_selector = MDButtonText(
            text="Seleccionar recurso"
        )

        self.boton_selector = MDButton(
            self.texto_selector,
            style="outlined"
        )

        self.boton_selector.bind(
            on_release=self.abrir_selector
        )

        self.contenedor_recursos.add_widget(
            self.boton_selector
        )

        contenido.add_widget(
            self.contenedor_recursos
        )

        self.lbl_advertencia = MDLabel(
            text="",
            size_hint_y=None,
            height=0,
            opacity=0,
            theme_text_color="Custom",
            text_color=(0.8, 0.4, 0.1, 1)
        )

        contenido.add_widget(
            self.lbl_advertencia
        )

        # =====================================
        # FECHA DE INICIO
        # =====================================

        contenido.add_widget(
            MDLabel(
                text="Inicio del bloqueo",
                bold=True,
                size_hint_y=None,
                height=dp(28)
            )
        )

        fila_inicio = MDBoxLayout(
            size_hint_y=None,
            height=dp(56),
            spacing=dp(8)
        )

        self.texto_fecha_inicio = MDButtonText(
            text="Seleccionar fecha"
        )

        self.boton_fecha_inicio = MDButton(
            self.texto_fecha_inicio,
            style="outlined",
            pos_hint={"center_y": 0.5}
        )

        self.boton_fecha_inicio.bind(
            on_release=lambda *args:
                self.abrir_calendario("inicio")
        )

        self.campo_hora_inicio = self.crear_campo(
            "Hora HH:MM"
        )

        fila_inicio.add_widget(
            self.boton_fecha_inicio
        )

        fila_inicio.add_widget(
            self.campo_hora_inicio
        )

        contenido.add_widget(fila_inicio)

        # =====================================
        # FECHA DE TÉRMINO
        # =====================================

        contenido.add_widget(
            MDLabel(
                text="Término del bloqueo",
                bold=True,
                size_hint_y=None,
                height=dp(28)
            )
        )

        fila_termino = MDBoxLayout(
            size_hint_y=None,
            height=dp(56),
            spacing=dp(8)
        )

        self.texto_fecha_termino = MDButtonText(
            text="Seleccionar fecha"
        )

        self.boton_fecha_termino = MDButton(
            self.texto_fecha_termino,
            style="outlined",
            pos_hint={"center_y": 0.5}
        )

        self.boton_fecha_termino.bind(
            on_release=lambda *args:
                self.abrir_calendario("termino")
        )

        self.campo_hora_termino = self.crear_campo(
            "Hora HH:MM"
        )

        fila_termino.add_widget(
            self.boton_fecha_termino
        )

        fila_termino.add_widget(
            self.campo_hora_termino
        )

        contenido.add_widget(fila_termino)

        # =====================================
        # MOTIVO
        # =====================================

        self.campo_motivo = self.crear_campo(
            "Motivo (opcional)"
        )

        self.campo_motivo.multiline = True
        self.campo_motivo.height = dp(90)

        contenido.add_widget(
            self.campo_motivo
        )

        self.lbl_zona_horaria = MDLabel(
            text="",
            halign="center",
            adaptive_height=True,
            theme_text_color="Secondary"
        )

        contenido.add_widget(
            self.lbl_zona_horaria
        )

        scroll.add_widget(contenido)

        layout.add_widget(scroll)

        # =====================================
        # FOOTER
        # =====================================

        footer = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL
        )

        footer.add_widget(MDBoxLayout())

        self.boton_guardar = MDButton(
            MDButtonText(
                text="Guardar bloqueo",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="text",
            pos_hint={"center_y": 0.5}
        )

        self.boton_guardar.bind(
            on_release=self.guardar
        )

        footer.add_widget(
            self.boton_guardar
        )

        footer.add_widget(MDBoxLayout())

        layout.add_widget(footer)

        self.add_widget(layout)

        self.actualizar_controles()

    # =====================================
    # COMPONENTES
    # =====================================

    def crear_campo(self, titulo):

        return MDTextField(
            MDTextFieldHintText(text=titulo), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False,
            size_hint_y=None,
            height=dp(56)
        )

    # =====================================
    # ENTRADA Y SALIDA
    # =====================================

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        self.lbl_establecimiento.text = (
            membresia["establecimiento"]["nombre"]
        )

        self.limpiar()

        self.cargar_datos()

    def on_leave(self, *args):

        self.version_carga += 1

        if self.menu is not None:

            self.menu.dismiss()
            self.menu = None

        if self.calendario is not None:

            self.calendario.dismiss()
            self.calendario = None

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "formulario_bloqueo"
        )

    # =====================================
    # CARGAR DATOS
    # =====================================

    def cargar_datos(self):

        app = MDApp.get_running_app()

        id_establecimiento = app.establecimiento_actual[
            "establecimiento"
        ]["id_establecimiento"]

        self.version_carga += 1
        version = self.version_carga

        self.cargando = True

        self.actualizar_controles()

        def tarea():

            establecimiento = obtener_establecimiento_admin(
                app.sesion,
                id_establecimiento
            )

            recursos = obtener_recursos(
                app.sesion,
                id_establecimiento
            )

            return establecimiento, recursos

        ejecutar_tarea(
            tarea=tarea,
            al_completar=lambda respuestas:
                self.resultado_datos(
                    respuestas,
                    version
                ),
            al_error=lambda mensaje:
                self.error_datos(
                    mensaje,
                    version
                )
        )

    def resultado_datos(self, respuestas, version):

        if not self.carga_vigente(version):
            return

        establecimiento, recursos = respuestas

        if (
            establecimiento is None
            or recursos is None
            or establecimiento.status_code != 200
            or recursos.status_code != 200
        ):

            self.error_datos(
                "No se pudieron cargar los datos.",
                version
            )
            return

        datos = establecimiento.json()

        try:

            self.zona_horaria = ZoneInfo(
                datos["zona_horaria"]
            )

        except (
            KeyError,
            TypeError,
            ZoneInfoNotFoundError
        ):

            self.error_datos(
                "La zona horaria del establecimiento no es válida.",
                version
            )
            return

        self.recursos = sorted(
            [
                r for r in recursos.json()
                if r["activo"]
            ],
            key=lambda r: r["nombre"].casefold()
        )

        self.lbl_zona_horaria.text = (
            f"Zona horaria: {self.zona_horaria.key}"
        )

        ahora = datetime.now(
            self.zona_horaria
        )

        inicio = (
            ahora + timedelta(hours=1)
        ).replace(
            minute=0,
            second=0,
            microsecond=0
        )

        termino = inicio + timedelta(hours=1)

        self.fecha_inicio = inicio.date()
        self.fecha_termino = termino.date()

        self.campo_hora_inicio.text = (
            inicio.strftime("%H:%M")
        )

        self.campo_hora_termino.text = (
            termino.strftime("%H:%M")
        )

        self.actualizar_fechas()

        self.cargando = False

        self.actualizar_controles()

    def error_datos(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False
        self.zona_horaria = None

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # ALCANCE DEL BLOQUEO
    # =====================================

    def cambiar_alcance(self, alcance):

        if self.procesando or self.cargando:
            return

        self.alcance = alcance

        self.actualizar_alcance()

        self.actualizar_controles()

    def actualizar_alcance(self):

        for clave, (boton, texto) in (
            self.botones_alcance.items()
        ):

            seleccionado = clave == self.alcance

            boton.md_bg_color = (
                AZUL if seleccionado else BLANCO
            )

            texto.text_color = (
                BLANCO if seleccionado else AZUL
            )

        es_recurso = (
            self.alcance == "recurso"
        )

        self.contenedor_recursos.height = (
            dp(110) if es_recurso else 0
        )

        self.contenedor_recursos.opacity = (
            1 if es_recurso else 0
        )

        self.lbl_advertencia.height = (
            0 if es_recurso else dp(48)
        )

        self.lbl_advertencia.opacity = (
            0 if es_recurso else 1
        )

        self.lbl_advertencia.text = (
            ""
            if es_recurso
            else "Este bloqueo afectará a todos los recursos del establecimiento."
        )

    # =====================================
    # SELECTOR DE RECURSOS
    # =====================================

    def abrir_selector(self, *args):

        if self.procesando or self.cargando:
            return

        busqueda = (
            self.buscador.text.strip().casefold()
        )

        recursos = [
            r for r in self.recursos
            if busqueda in r["nombre"].casefold()
        ]

        if not recursos:

            mostrar_dialogo(
                "Información",
                "No se encontraron recursos activos."
            )
            return

        items = []

        for recurso in recursos:

            items.append({
                "text": recurso["nombre"],
                "on_release": lambda r=recurso:
                    self.seleccionar_recurso(r)
            })

        self.menu = MDDropdownMenu(
            caller=self.boton_selector,
            items=items,
            width_mult=4
        )

        self.menu.open()

    def seleccionar_recurso(self, recurso):

        if self.menu is not None:

            self.menu.dismiss()
            self.menu = None

        self.recurso_actual = recurso

        nombre = recurso["nombre"]

        if len(nombre) > 25:

            nombre = nombre[:22] + "..."

        self.texto_selector.text = nombre

        self.actualizar_controles()

    # =====================================
    # CALENDARIOS
    # =====================================

    def abrir_calendario(self, tipo):

        if (
            self.procesando
            or self.cargando
            or self.zona_horaria is None
        ):
            return

        fecha = (
            self.fecha_inicio
            if tipo == "inicio"
            else self.fecha_termino
        )

        self.calendario = MDModalDatePicker(
            year=fecha.year,
            month=fecha.month,
            day=fecha.day
        )

        self.calendario.bind(
            on_ok=lambda instancia, *args:
                self.seleccionar_fecha(
                    instancia,
                    tipo
                ),
            on_cancel=lambda *args:
                self.cerrar_calendario()
        )

        self.calendario.open()

    def seleccionar_fecha(self, calendario, tipo):

        fechas = calendario.get_date()

        if fechas:

            fecha = fechas[0]

            if tipo == "inicio":

                self.fecha_inicio = fecha

                if self.fecha_termino < fecha:

                    self.fecha_termino = fecha

            else:

                self.fecha_termino = fecha

            self.actualizar_fechas()

        self.cerrar_calendario()

    def cerrar_calendario(self):

        if self.calendario is not None:

            self.calendario.dismiss()
            self.calendario = None

    def actualizar_fechas(self):

        self.texto_fecha_inicio.text = (
            self.fecha_inicio.strftime("%d/%m/%Y")
            if self.fecha_inicio
            else "Seleccionar fecha"
        )

        self.texto_fecha_termino.text = (
            self.fecha_termino.strftime("%d/%m/%Y")
            if self.fecha_termino
            else "Seleccionar fecha"
        )

    # =====================================
    # CONSTRUIR FECHAS CON ZONA HORARIA
    # =====================================

    def construir_fecha(self, fecha, texto_hora):

        hora = time.fromisoformat(
            texto_hora.strip()
        )

        if hora.tzinfo is not None:
            raise ValueError

        local = datetime.combine(
            fecha,
            hora
        )

        posibles = {}

        for fold in (0, 1):

            candidata = local.replace(
                tzinfo=self.zona_horaria,
                fold=fold
            )

            utc = candidata.astimezone(
                timezone.utc
            )

            regreso = utc.astimezone(
                self.zona_horaria
            )

            if regreso.replace(tzinfo=None) == local:

                posibles[utc] = candidata

        if len(posibles) != 1:

            raise ValueError(
                "La hora es inexistente o ambigua por un cambio de horario."
            )

        return next(iter(posibles.values()))

    # =====================================
    # VALIDACIÓN
    # =====================================

    def guardar(self, *args):

        if self.procesando or self.cargando:
            return

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        if membresia["rol"] not in (
            "propietario",
            "administrador",
            "trabajador"
        ):

            mostrar_dialogo(
                "Error",
                "No tienes permisos."
            )
            return

        if self.zona_horaria is None:
            return

        if (
            self.alcance == "recurso"
            and self.recurso_actual is None
        ):

            mostrar_dialogo(
                "Error",
                "Selecciona un recurso."
            )
            return

        if not self.fecha_inicio or not self.fecha_termino:

            mostrar_dialogo(
                "Error",
                "Selecciona las fechas."
            )
            return

        try:

            inicio = self.construir_fecha(
                self.fecha_inicio,
                self.campo_hora_inicio.text
            )

            termino = self.construir_fecha(
                self.fecha_termino,
                self.campo_hora_termino.text
            )

        except ValueError as error:

            mensaje = str(error)

            if "ambigua" not in mensaje:

                mensaje = (
                    "Ingresa horas válidas. Ejemplo: 09:00."
                )

            mostrar_dialogo(
                "Error",
                mensaje
            )
            return

        inicio_utc = inicio.astimezone(
            timezone.utc
        )

        termino_utc = termino.astimezone(
            timezone.utc
        )

        if termino_utc <= inicio_utc:

            mostrar_dialogo(
                "Error",
                "El término debe ser posterior al inicio."
            )
            return

        if termino_utc <= datetime.now(timezone.utc):

            mostrar_dialogo(
                "Error",
                "El bloqueo no puede haber terminado."
            )
            return

        motivo = (
            self.campo_motivo.text.strip()
            or None
        )

        if motivo and len(motivo) > 1000:

            mostrar_dialogo(
                "Error",
                "El motivo admite hasta 1000 caracteres."
            )
            return

        datos = {
            "id_recurso": (
                self.recurso_actual["id_recurso"]
                if self.alcance == "recurso"
                else None
            ),
            "fecha_inicio": inicio.isoformat(),
            "fecha_termino": termino.isoformat(),
            "motivo": motivo
        }

        id_establecimiento = membresia[
            "establecimiento"
        ]["id_establecimiento"]

        if self.alcance == "establecimiento":

            self.confirmar_bloqueo_general(
                id_establecimiento,
                datos
            )

        else:

            self.enviar_bloqueo(
                id_establecimiento,
                datos
            )

    # =====================================
    # CONFIRMACIÓN
    # =====================================

    def confirmar_bloqueo_general(
        self,
        id_establecimiento,
        datos
    ):

        cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        confirmar = MDButton(
            MDButtonText(text="Confirmar"),
            style="text"
        )

        cancelar.bind(
            on_release=lambda *args:
                self.dialogo.dismiss()
        )

        confirmar.bind(
            on_release=lambda *args:
                self.enviar_bloqueo(
                    id_establecimiento,
                    datos
                )
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text="Bloquear establecimiento"
            ),
            MDDialogSupportingText(
                text=(
                    "Todos los recursos quedarán bloqueados "
                    "durante el intervalo seleccionado.\n\n"
                    "¿Deseas continuar?"
                )
            ),
            MDDialogButtonContainer(
                cancelar,
                confirmar
            )
        )

        self.dialogo.open()

    # =====================================
    # ENVIAR SOLICITUD
    # =====================================

    def enviar_bloqueo(
        self,
        id_establecimiento,
        datos
    ):

        if self.procesando:
            return

        if self.dialogo is not None:

            self.dialogo.dismiss()
            self.dialogo = None

        app = MDApp.get_running_app()

        self.procesando = True

        self.actualizar_controles()

        ejecutar_tarea(
            tarea=lambda: crear_bloqueo(
                app.sesion,
                id_establecimiento,
                datos
            ),
            al_completar=self.resultado_guardado,
            al_error=self.error_guardado
        )

    # =====================================
    # RESPUESTA DEL BACKEND
    # =====================================

    def resultado_guardado(self, respuesta):

        self.procesando = False

        self.actualizar_controles()

        if (
            respuesta is not None
            and respuesta.status_code == 201
        ):

            self.limpiar()

            self.manager.current = "bloqueos"

            mostrar_dialogo(
                "Bloqueo creado",
                "El bloqueo se registró correctamente."
            )
            return

        mensaje = "No se pudo crear el bloqueo."

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "No se encontró el recurso.",
                409: "Existen reservas afectadas.",
                422: "Revisa las fechas y horas.",
                429: "Demasiadas solicitudes."
            }

            mensaje = mensajes.get(
                respuesta.status_code,
                mensaje
            )

            try:

                detalle = respuesta.json().get(
                    "detail"
                )

                if isinstance(detalle, str):

                    mensaje = detalle

                elif isinstance(detalle, dict):

                    mensaje = detalle.get(
                        "mensaje",
                        mensaje
                    )

                    cantidad = detalle.get(
                        "cantidad"
                    )

                    reservas = detalle.get(
                        "ids_reservas",
                        []
                    )

                    if cantidad is not None:

                        mensaje += (
                            f"\n\nReservas afectadas: {cantidad}"
                        )

                    if reservas:

                        ids = ", ".join(
                            str(i) for i in reservas[:10]
                        )

                        mensaje += f"\nIDs: {ids}"

                        if len(reservas) > 10:
                            mensaje += "\n..."

            except ValueError:
                pass

            print("HTTP:", respuesta.status_code)
            print("Respuesta:", respuesta.text)

        mostrar_dialogo("Error", mensaje)

    def error_guardado(self, mensaje):

        self.procesando = False

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # CONTROLES
    # =====================================

    def actualizar_controles(self):

        bloqueado = (
            self.procesando or self.cargando
        )

        es_recurso = (
            self.alcance == "recurso"
        )

        self.boton_volver.disabled = (
            self.procesando
        )

        self.contenedor_recursos.disabled = (
            bloqueado or not es_recurso
        )

        self.boton_selector.disabled = (
            bloqueado
            or not es_recurso
            or not self.recursos
        )

        for boton, texto in (
            self.botones_alcance.values()
        ):

            boton.disabled = bloqueado

        campos = [
            self.boton_fecha_inicio,
            self.boton_fecha_termino,
            self.campo_hora_inicio,
            self.campo_hora_termino,
            self.campo_motivo
        ]

        for campo in campos:

            campo.disabled = (
                bloqueado
                or self.zona_horaria is None
            )

        self.boton_guardar.disabled = (
            bloqueado
            or self.zona_horaria is None
            or (
                es_recurso
                and self.recurso_actual is None
            )
        )

    # =====================================
    # LIMPIEZA Y NAVEGACIÓN
    # =====================================

    def limpiar(self):

        self.recursos = []
        self.recurso_actual = None

        self.alcance = "recurso"

        self.zona_horaria = None

        self.fecha_inicio = None
        self.fecha_termino = None

        self.cargando = False

        self.buscador.text = ""

        self.texto_selector.text = (
            "Seleccionar recurso"
        )

        self.campo_hora_inicio.text = ""
        self.campo_hora_termino.text = ""
        self.campo_motivo.text = ""

        self.lbl_zona_horaria.text = ""

        self.actualizar_fechas()
        self.actualizar_alcance()
        self.actualizar_controles()

    def volver(self, *args):

        if self.procesando:
            return

        self.limpiar()

        self.manager.current = "bloqueos"