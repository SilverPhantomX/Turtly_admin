from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from views.header import TituloEncabezado
from kivymd.uix.button import (
    MDButton,
    MDButtonText,
    MDIconButton
)
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)
from kivymd.uix.selectioncontrol import MDSwitch

from kivy.metrics import dp

from views.componentes import mostrar_dialogo
from services.lecturas_offline import mensaje_copia
from services.tareas import ejecutar_tarea

from services.configuracion_service import (
    obtener_configuracion,
    actualizar_configuracion
)

from services.establecimiento_service import (
    obtener_establecimiento_admin
)


# Color principal definido en views.estilos.

class ConfiguracionScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.datos_originales = {}
        self.id_establecimiento = None

        self.cargando = False
        self.procesando = False
        self.version_carga = 0

        self.interruptores = {}
        self.campos = {}
        self.contenedores = {}
        self.botones_asignacion = {}

        self.modo_asignacion = "manual"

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

        self.lbl_establecimiento = TituloEncabezado(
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
                text="Configuración",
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
            padding=dp(15),
            spacing=dp(10)
        )

        self.lbl_estado = MDLabel(
            text="",
            halign="center",
            size_hint_y=None,
            height=0,
            opacity=0
        )

        contenido.add_widget(self.lbl_estado)

        # =====================================
        # CONFIRMACIÓN
        # =====================================

        contenido.add_widget(
            self.crear_titulo(
                "Confirmación de reservas"
            )
        )

        contenido.add_widget(
            self.crear_interruptor(
                "confirmacion_automatica",
                "Confirmación automática"
            )
        )

        self.lbl_confirmacion = self.crear_ayuda(
            ""
        )

        contenido.add_widget(
            self.lbl_confirmacion
        )

        contenido.add_widget(
            self.crear_campo_condicional(
                "tiempo_confirmacion_minutos",
                "Tiempo de confirmación (min)"
            )
        )

        # =====================================
        # CANCELACIONES
        # =====================================

        contenido.add_widget(
            self.crear_titulo("Cancelaciones")
        )

        contenido.add_widget(
            self.crear_interruptor(
                "permite_cancelacion",
                "Permitir cancelaciones"
            )
        )

        contenido.add_widget(
            self.crear_campo_condicional(
                "horas_limite_cancelacion",
                "Horas límite de cancelación"
            )
        )

        # =====================================
        # DISPONIBILIDAD
        # =====================================

        contenido.add_widget(
            self.crear_titulo("Disponibilidad")
        )

        fila_anticipacion = MDBoxLayout(
            size_hint_y=None,
            height=dp(64),
            spacing=dp(8)
        )

        fila_anticipacion.add_widget(
            self.crear_campo(
                "anticipacion_minima_minutos",
                "Anticipación mín. (min)"
            )
        )

        fila_anticipacion.add_widget(
            self.crear_campo(
                "anticipacion_maxima_dias",
                "Anticipación máx. (días)"
            )
        )

        contenido.add_widget(
            fila_anticipacion
        )

        contenido.add_widget(
            self.crear_campo(
                "intervalo_reserva_minutos",
                "Intervalo de reserva (min)"
            )
        )

        contenido.add_widget(
            self.crear_ayuda(
                "Define cada cuántos minutos "
                "puede comenzar una reserva."
            )
        )

        # =====================================
        # LÍMITES
        # =====================================

        contenido.add_widget(
            self.crear_titulo(
                "Límites por usuario"
            )
        )

        contenido.add_widget(
            self.crear_interruptor(
                "limitar_reservas",
                "Limitar reservas activas"
            )
        )

        contenido.add_widget(
            self.crear_campo_condicional(
                "max_reservas_activas",
                "Máximo de reservas activas"
            )
        )

        # =====================================
        # ASIGNACIÓN DE RECURSOS
        # =====================================

        contenido.add_widget(
            self.crear_titulo(
                "Asignación de recursos"
            )
        )

        fila_asignacion = MDBoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8)
        )

        opciones = [
            ("Manual", "manual"),
            ("Automática", "automatica")
        ]

        for titulo, modo in opciones:

            seleccionado = (
                modo == self.modo_asignacion
            )

            texto = MDButtonText(
                text=titulo,
                theme_text_color="Custom",
                text_color=(
                    BLANCO if seleccionado else AZUL
                )
            )

            boton = MDButton(
                texto,
                style="filled",
                theme_width="Custom", theme_height="Custom",
                size_hint=(1, None), height=dp(48),
                theme_bg_color="Custom",
                md_bg_color=(
                    AZUL if seleccionado else BLANCO
                ),
                theme_line_color="Custom",
                line_color=AZUL
            )

            boton.bind(
                on_release=lambda *args, m=modo:
                    self.cambiar_asignacion(m)
            )

            self.botones_asignacion[modo] = (
                boton,
                texto
            )

            fila_asignacion.add_widget(boton)

        contenido.add_widget(fila_asignacion)

        self.lbl_asignacion = self.crear_ayuda(
            ""
        )

        contenido.add_widget(
            self.lbl_asignacion
        )

        # =====================================
        # REQUISITOS
        # =====================================

        contenido.add_widget(
            self.crear_titulo(
                "Requisitos adicionales"
            )
        )

        requisitos = [
            (
                "requiere_codigo_acceso",
                "Requerir código de acceso"
            ),
            (
                "requiere_motivo",
                "Requerir motivo de reserva"
            ),
            (
                "permite_acompanantes",
                "Permitir acompañantes"
            )
        ]

        for clave, titulo in requisitos:

            contenido.add_widget(
                self.crear_interruptor(
                    clave,
                    titulo
                )
            )

        # =====================================
        # INSTRUCCIONES
        # =====================================

        contenido.add_widget(
            self.crear_titulo(
                "Instrucciones de reserva"
            )
        )

        self.campo_instrucciones = MDTextField(
            MDTextFieldHintText(
                text="Instrucciones para el usuario"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=True,
            size_hint_y=None,
            height=dp(110)
        )

        contenido.add_widget(
            self.campo_instrucciones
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

        self.texto_guardar = MDButtonText(
            text="Guardar configuración",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        self.boton_guardar = MDButton(
            self.texto_guardar,
            style="text",
            pos_hint={"center_y": 0.5}
        )

        self.boton_guardar.bind(
            on_release=self.guardar
        )

        footer.add_widget(self.boton_guardar)

        footer.add_widget(MDBoxLayout())

        layout.add_widget(footer)

        self.add_widget(layout)

        self.actualizar_visibilidad()
        self.actualizar_asignacion()
        self.actualizar_controles()

    # =====================================
    # COMPONENTES
    # =====================================

    def crear_titulo(self, texto):

        return MDLabel(
            text=texto,
            bold=True,
            size_hint_y=None,
            height=dp(30),
            theme_text_color="Custom",
            text_color=AZUL
        )

    def crear_ayuda(self, texto):

        return MDLabel(
            text=texto,
            adaptive_height=True,
            theme_text_color="Secondary"
        )

    def crear_interruptor(self, clave, titulo):

        fila = MDBoxLayout(
            size_hint_y=None,
            height=dp(44),
            spacing=dp(8)
        )

        fila.add_widget(
            MDLabel(text=titulo)
        )

        interruptor = MDSwitch(
            pos_hint={"center_y": 0.5}
        )

        self.interruptores[clave] = (
            interruptor
        )

        interruptor.bind(
            active=self.cambio_interruptor
        )

        fila.add_widget(interruptor)

        return fila

    def crear_campo(self, clave, titulo):

        campo = MDTextField(
            MDTextFieldHintText(text=titulo), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=dp(56)
        )

        self.campos[clave] = campo

        return campo

    def crear_campo_condicional(
        self,
        clave,
        titulo
    ):

        contenedor = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(64)
        )

        campo = self.crear_campo(
            clave,
            titulo
        )

        contenedor.add_widget(campo)

        self.contenedores[clave] = (
            contenedor
        )

        return contenedor

    # =====================================
    # PERMISOS Y NAVEGACIÓN
    # =====================================

    def puede_editar(self):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        return (
            membresia is not None
            and membresia["rol"] in (
                "propietario",
                "administrador"
            )
        )

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        establecimiento = membresia[
            "establecimiento"
        ]

        self.id_establecimiento = establecimiento[
            "id_establecimiento"
        ]

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.datos_originales = {}

        self.cargar_configuracion()

    def on_leave(self, *args):

        self.version_carga += 1

    def volver(self, *args):

        if self.procesando:
            return

        self.manager.current = "gestion"

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "configuracion"
        )

    # =====================================
    # CARGAR CONFIGURACIÓN
    # =====================================

    def cargar_configuracion(self):

        app = MDApp.get_running_app()

        self.version_carga += 1

        version = self.version_carga

        id_establecimiento = (
            self.id_establecimiento
        )

        self.cargando = True

        self.mostrar_estado(
            "Cargando configuración..."
        )

        self.actualizar_controles()

        ejecutar_tarea(
            tarea=lambda: obtener_configuracion(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.resultado_configuracion(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_configuracion(
        self,
        respuesta,
        version
    ):

        if not self.carga_vigente(version):
            return

        if (
            respuesta is None
            or respuesta.status_code != 200
        ):

            self.error_carga(
                mensaje_copia(respuesta, "No se pudo cargar la configuración."),
                version
            )
            return

        self.datos_originales = respuesta.json()

        datos = self.datos_originales

        for clave, interruptor in (
            self.interruptores.items()
        ):

            if clave == "limitar_reservas":

                interruptor.active = (
                    datos.get("max_reservas_activas")
                    is not None
                )

            else:

                interruptor.active = bool(
                    datos.get(clave, False)
                )

        for clave, campo in self.campos.items():

            valor = datos.get(clave)

            if (
                clave == "max_reservas_activas"
                and valor is None
            ):

                valor = 3

            campo.text = (
                str(valor)
                if valor is not None
                else ""
            )

        self.campo_instrucciones.text = (
            datos.get("instrucciones_reserva")
            or ""
        )

        self.modo_asignacion = datos.get(
            "modo_asignacion",
            "manual"
        )

        self.cargando = False

        self.mostrar_estado("")

        self.actualizar_visibilidad()
        self.actualizar_asignacion()
        self.actualizar_controles()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.datos_originales = {}

        self.mostrar_estado(mensaje)

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)

    def mostrar_estado(self, mensaje):

        self.lbl_estado.text = mensaje

        self.lbl_estado.opacity = (
            1 if mensaje else 0
        )

        self.lbl_estado.height = (
            dp(32) if mensaje else 0
        )

    # =====================================
    # INTERRUPTORES
    # =====================================

    def cambio_interruptor(self, *args):

        if self.cargando:
            return

        self.actualizar_visibilidad()
        self.actualizar_controles()

    def mostrar_campo(self, clave, visible):

        contenedor = self.contenedores[clave]
        campo = self.campos[clave]

        contenedor.height = (
            dp(64) if visible else 0
        )

        contenedor.opacity = (
            1 if visible else 0
        )

        campo.height = (
            dp(56) if visible else 0
        )

        contenedor.disabled = not visible

    def actualizar_visibilidad(self):

        automatica = self.interruptores[
            "confirmacion_automatica"
        ].active

        permite_cancelacion = self.interruptores[
            "permite_cancelacion"
        ].active

        limitar_reservas = self.interruptores[
            "limitar_reservas"
        ].active

        self.mostrar_campo(
            "tiempo_confirmacion_minutos",
            not automatica
        )

        self.mostrar_campo(
            "horas_limite_cancelacion",
            permite_cancelacion
        )

        self.mostrar_campo(
            "max_reservas_activas",
            limitar_reservas
        )

        self.lbl_confirmacion.text = (
            "Las reservas se confirmarán automáticamente."
            if automatica
            else "Las reservas deberán ser confirmadas por el personal."
        )

    # =====================================
    # ASIGNACIÓN
    # =====================================

    def cambiar_asignacion(self, modo):

        if (
            self.cargando
            or self.procesando
            or not self.puede_editar()
        ):
            return

        self.modo_asignacion = modo

        self.actualizar_asignacion()

    def actualizar_asignacion(self):

        for modo, (boton, texto) in (
            self.botones_asignacion.items()
        ):

            seleccionado = (
                modo == self.modo_asignacion
            )

            boton.md_bg_color = (
                AZUL if seleccionado else BLANCO
            )

            texto.text_color = (
                BLANCO if seleccionado else AZUL
            )

        if self.modo_asignacion == "manual":

            self.lbl_asignacion.text = (
                "El usuario seleccionará el recurso "
                "que desea reservar."
            )

        else:

            self.lbl_asignacion.text = (
                "El sistema asignará un recurso "
                "compatible y disponible automáticamente."
            )

    # =====================================
    # VALIDACIONES
    # =====================================

    def obtener_entero(
        self,
        clave,
        nombre,
        minimo,
        maximo=None
    ):

        texto = self.campos[
            clave
        ].text.strip()

        if not texto.isdecimal():

            raise ValueError(
                f"{nombre} debe ser un número entero."
            )

        try:

            valor = int(texto)

        except ValueError:

            raise ValueError(
                f"{nombre} no es válido."
            )

        if valor < minimo:

            raise ValueError(
                f"{nombre} debe ser mayor "
                f"o igual a {minimo}."
            )

        if maximo is not None and valor > maximo:

            raise ValueError(
                f"{nombre} no puede superar {maximo}."
            )

        return valor

    def construir_datos(self):

        datos = {}

        for clave, interruptor in (
            self.interruptores.items()
        ):

            if clave != "limitar_reservas":

                datos[clave] = (
                    interruptor.active
                )

        if datos["confirmacion_automatica"]:

            datos["tiempo_confirmacion_minutos"] = (
                self.datos_originales[
                    "tiempo_confirmacion_minutos"
                ]
            )

        else:

            datos["tiempo_confirmacion_minutos"] = (
                self.obtener_entero(
                    "tiempo_confirmacion_minutos",
                    "El tiempo de confirmación",
                    1,
                    10080
                )
            )

        if datos["permite_cancelacion"]:

            datos["horas_limite_cancelacion"] = (
                self.obtener_entero(
                    "horas_limite_cancelacion",
                    "El límite de cancelación",
                    0
                )
            )

        else:

            datos["horas_limite_cancelacion"] = (
                self.datos_originales[
                    "horas_limite_cancelacion"
                ]
            )

        datos["anticipacion_minima_minutos"] = (
            self.obtener_entero(
                "anticipacion_minima_minutos",
                "La anticipación mínima",
                0
            )
        )

        datos["anticipacion_maxima_dias"] = (
            self.obtener_entero(
                "anticipacion_maxima_dias",
                "La anticipación máxima",
                1
            )
        )

        datos["intervalo_reserva_minutos"] = (
            self.obtener_entero(
                "intervalo_reserva_minutos",
                "El intervalo de reserva",
                1
            )
        )

        if (
            datos["anticipacion_minima_minutos"]
            >= datos["anticipacion_maxima_dias"] * 1440
        ):

            raise ValueError(
                "La anticipación mínima debe ser "
                "inferior a la anticipación máxima."
            )

        if self.interruptores["limitar_reservas"].active:

            datos["max_reservas_activas"] = (
                self.obtener_entero(
                    "max_reservas_activas",
                    "El máximo de reservas activas",
                    1
                )
            )

        else:

            datos["max_reservas_activas"] = None

        datos["modo_asignacion"] = (
            self.modo_asignacion
        )

        instrucciones = (
            self.campo_instrucciones.text.strip()
            or None
        )

        if instrucciones and len(instrucciones) > 5000:

            raise ValueError(
                "Las instrucciones admiten "
                "hasta 5000 caracteres."
            )

        datos["instrucciones_reserva"] = (
            instrucciones
        )

        return datos

    # =====================================
    # GUARDAR CONFIGURACIÓN
    # =====================================

    def guardar(self, *args):

        if (
            self.cargando
            or self.procesando
            or not self.puede_editar()
            or not self.datos_originales
        ):
            return

        try:

            datos = self.construir_datos()

        except ValueError as error:

            mostrar_dialogo(
                "Error",
                str(error)
            )
            return

        cambios = {
            clave: valor
            for clave, valor in datos.items()
            if valor != self.datos_originales.get(clave)
        }

        if not cambios:

            mostrar_dialogo(
                "Información",
                "No se realizaron cambios."
            )
            return

        app = MDApp.get_running_app()

        id_establecimiento = (
            self.id_establecimiento
        )

        version = self.version_carga

        self.procesando = True

        self.actualizar_controles()

        def tarea():

            respuesta = actualizar_configuracion(
                app.sesion,
                id_establecimiento,
                cambios
            )

            return respuesta

        ejecutar_tarea(
            tarea=tarea,
            al_completar=lambda respuesta:
                self.resultado_guardado(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_guardado(
                    mensaje,
                    version
                )
        )

    # =====================================
    # RESULTADO DEL GUARDADO
    # =====================================

    def resultado_guardado(
        self,
        respuesta,
        version
    ):

        if not self.carga_vigente(version):

            self.procesando = False
            return

        if (
            respuesta is not None
            and respuesta.status_code == 200
        ):

            self.datos_originales = respuesta.json()

            self.actualizar_establecimiento(
                version
            )

            return

        self.procesando = False

        self.actualizar_controles()

        mensaje = (
            "No se pudo guardar la configuración."
        )

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "No se encontró el establecimiento.",
                409: "Existe un conflicto con la configuración.",
                422: "Revisa los valores ingresados.",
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

            except ValueError:
                pass


        mostrar_dialogo("Error", mensaje)

    def error_guardado(self, mensaje, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # ACTUALIZAR ESTADO DEL ESTABLECIMIENTO
    # =====================================

    def actualizar_establecimiento(self, version):

        app = MDApp.get_running_app()

        id_establecimiento = (
            self.id_establecimiento
        )

        ejecutar_tarea(
            tarea=lambda: obtener_establecimiento_admin(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.finalizar_guardado(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.finalizar_guardado(
                    None,
                    version
                )
        )

    def finalizar_guardado(
        self,
        respuesta,
        version
    ):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.actualizar_controles()

        mensaje = (
            "La configuración se guardó correctamente."
        )

        if (
            respuesta is not None
            and respuesta.status_code == 200
        ):

            datos = respuesta.json()

            app = MDApp.get_running_app()

            membresia = app.establecimiento_actual

            if (
                membresia is not None
                and membresia["establecimiento"][
                    "id_establecimiento"
                ] == self.id_establecimiento
            ):

                establecimiento = membresia[
                    "establecimiento"
                ]

                for clave in (
                    "nombre",
                    "ciudad",
                    "activo",
                    "publicado",
                    "logo_url"
                ):

                    if clave in datos:

                        establecimiento[clave] = (
                            datos[clave]
                        )

        else:

            mensaje += (
                "\n\nNo se pudo actualizar "
                "el estado de publicación."
            )

        self.manager.current = "gestion"

        mostrar_dialogo(
            "Configuración actualizada",
            mensaje
        )

    # =====================================
    # CONTROLES
    # =====================================

    def actualizar_controles(self):

        bloqueado = (
            self.cargando
            or self.procesando
            or not self.datos_originales
            or not self.puede_editar()
        )

        for interruptor in (
            self.interruptores.values()
        ):

            interruptor.disabled = bloqueado

        for campo in self.campos.values():

            campo.disabled = bloqueado

        for boton, texto in (
            self.botones_asignacion.values()
        ):

            boton.disabled = bloqueado

        self.campo_instrucciones.disabled = (
            bloqueado
        )

        self.boton_guardar.disabled = (
            bloqueado
        )

        self.boton_volver.disabled = (
            self.procesando
        )

        self.texto_guardar.text = (
            "Guardando..."
            if self.procesando
            else "Guardar configuración"
        )
