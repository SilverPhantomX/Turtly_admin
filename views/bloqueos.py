from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from datetime import datetime, timezone
from services.lecturas_offline import mensaje_copia
from services.fechas import mostrar_fecha_hora

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from views.header import TituloEncabezado
from kivymd.uix.card import MDCard
from kivymd.uix.button import (
    MDButton,
    MDButtonText,
    MDIconButton
)
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)
from kivymd.uix.selectioncontrol import MDCheckbox

from kivy.metrics import dp
from kivy.clock import Clock

from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo

from services.tareas import ejecutar_tarea
from services.recurso_service import obtener_recursos
from services.bloqueo_service import (
    obtener_bloqueos,
    desactivar_bloqueo,
    reactivar_bloqueo
)
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)


# Color principal definido en views.estilos.

VERDE = (0.1, 0.6, 0.3, 1)
GRIS = (0.5, 0.5, 0.5, 1)
NARANJA = (0.9, 0.5, 0.1, 1)


class BloqueosScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.bloqueos = []
        self.recursos = {}
        self.tarjetas = {}

        self.id_establecimiento = None
        self.rol = None
        self.version_carga = 0

        self.cargando = False
        self.evento_busqueda = None
        self.procesando_estado = False
        self.dialogo = None

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # =====================================
        # ENCABEZADO
        # =====================================

        header = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(90),
            md_bg_color=AZUL
        )

        fila = MDBoxLayout(
            size_hint_y=None,
            height=dp(60)
        )

        volver = MDIconButton(
            icon="arrow-left",
            theme_icon_color="Custom",
            icon_color=BLANCO,
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5}
        )

        volver.bind(
            on_release=self.volver_atras
        )

        fila.add_widget(volver)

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
                text="Bloqueos",
                bold=True,
                halign="center",
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        fila.add_widget(titulos)

        fila.add_widget(
            MDBoxLayout(
                size_hint_x=None,
                width=dp(40)
            )
        )

        header.add_widget(fila)

        self.lbl_cantidad = MDLabel(
            text="Bloqueos: 0",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        header.add_widget(
            self.lbl_cantidad
        )

        layout.add_widget(header)

        # =====================================
        # BUSCADOR Y BOTÓN CREAR
        # =====================================

        controles = MDBoxLayout(
            size_hint_y=None,
            height=dp(72),
            padding=dp(10),
            spacing=dp(8)
        )

        self.buscador = MDTextField(
            MDTextFieldHintText(
                text="Buscar bloqueo"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False
        )

        self.buscador.bind(
            text=self.programar_busqueda
        )

        controles.add_widget(
            self.buscador
        )

        self.boton_crear = MDButton(
            MDButtonText(
                text="+ Nuevo",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_y": 0.5}
        )

        self.boton_crear.bind(
            on_release=self.nuevo_bloqueo
        )

        controles.add_widget(
            self.boton_crear
        )

        layout.add_widget(controles)

        # =====================================
        # FILTROS
        # =====================================

        filtros = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(44),
            padding=[dp(8), 0, dp(8), 0]
        )

        self.check_inactivos = MDCheckbox(
            size_hint=(None, None),
            size=(dp(40), dp(40))
        )

        self.check_inactivos.bind(
            active=self.filtrar_bloqueos
        )

        filtros.add_widget(
            self.check_inactivos
        )

        filtros.add_widget(
            MDLabel(text="Inactivos")
        )

        self.check_pasados = MDCheckbox(
            size_hint=(None, None),
            size=(dp(40), dp(40))
        )

        self.check_pasados.bind(
            active=self.filtrar_bloqueos
        )

        filtros.add_widget(
            self.check_pasados
        )

        filtros.add_widget(
            MDLabel(text="Pasados")
        )

        layout.add_widget(filtros)

        # =====================================
        # LISTADO
        # =====================================

        scroll = MDScrollView(
            do_scroll_x=False,
            bar_width=dp(4)
        )

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(10),
            spacing=dp(10)
        )

        scroll.add_widget(self.lista)

        layout.add_widget(scroll)

        # =====================================
        # NAVEGACIÓN INFERIOR
        # =====================================

        layout.add_widget(
            BarraNavegacion(
                pantalla_actual="gestion"
            )
        )

        self.add_widget(layout)

    # =====================================
    # PERMISOS Y NAVEGACIÓN
    # =====================================

    def puede_editar(self):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False

        return self.rol in (
            "propietario",
            "administrador",
            "trabajador"
        )

    def volver_atras(self, *args):

        self.manager.current = "gestion"

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        establecimiento = membresia["establecimiento"]

        self.id_establecimiento = (
            establecimiento["id_establecimiento"]
        )

        self.rol = membresia["rol"]

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.bloqueos = []
        self.recursos = {}
        self.tarjetas.clear()

        self.buscador.text = ""

        self.cargar_bloqueos()

    def on_leave(self, *args):

        self.version_carga += 1

        if self.evento_busqueda is not None:

            self.evento_busqueda.cancel()
            self.evento_busqueda = None

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "bloqueos"
        )

    # =====================================
    # CONSULTAS API
    # =====================================

    def cargar_bloqueos(self):

        app = MDApp.get_running_app()

        self.version_carga += 1
        version = self.version_carga

        id_establecimiento = self.id_establecimiento

        self.cargando = True

        self.boton_crear.disabled = True

        self.mostrar_mensaje(
            "Cargando bloqueos..."
        )

        def tarea():

            recursos = obtener_recursos(
                app.sesion,
                id_establecimiento,
                incluir_inactivos=True
            )

            bloqueos = obtener_bloqueos(
                app.sesion,
                id_establecimiento,
                incluir_inactivos=True,
                incluir_pasados=True
            )

            return recursos, bloqueos

        ejecutar_tarea(
            tarea=tarea,
            al_completar=lambda respuestas:
                self.resultado_bloqueos(
                    respuestas,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_bloqueos(
        self,
        respuestas,
        version
    ):

        if not self.carga_vigente(version):
            return

        recursos, bloqueos = respuestas

        if (
            recursos is None
            or bloqueos is None
            or recursos.status_code != 200
            or bloqueos.status_code != 200
        ):

            self.error_carga(
                mensaje_copia(bloqueos if bloqueos is not None and not bloqueos.ok else recursos, "No se pudieron cargar los bloqueos."),
                version
            )
            return

        self.recursos = {
            recurso["id_recurso"]: recurso
            for recurso in recursos.json()
        }

        self.bloqueos = bloqueos.json()

        self.tarjetas.clear()

        self.cargando = False

        self.boton_crear.disabled = (
            not self.puede_editar()
            or self.procesando_estado
        )

        self.filtrar_bloqueos()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.bloqueos = []
        self.tarjetas.clear()

        self.boton_crear.disabled = (
            not self.puede_editar()
            or self.procesando_estado
        )

        self.mostrar_mensaje(mensaje)

    def mostrar_mensaje(self, mensaje):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = "Bloqueos: 0"

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                size_hint_y=None,
                height=dp(60)
            )
        )

    # =====================================
    # INFORMACIÓN DEL BLOQUEO
    # =====================================

    def nombre_recurso(self, bloqueo):

        identificador = bloqueo["id_recurso"]

        if identificador is None:

            return "Todo el establecimiento"

        recurso = self.recursos.get(
            identificador
        )

        if recurso is None:

            return f"Recurso #{identificador}"

        return recurso["nombre"]

    def convertir_fecha(self, fecha):

        return datetime.fromisoformat(
            fecha.replace("Z", "+00:00")
        )

    def formatear_fecha(self, fecha):
        membresia = MDApp.get_running_app().establecimiento_actual or {}
        zona = membresia.get("establecimiento", {}).get("zona_horaria")
        return mostrar_fecha_hora(fecha, zona)

    def obtener_estado(self, bloqueo):

        if not bloqueo["activo"]:

            return "Inactivo", GRIS

        ahora = datetime.now(timezone.utc)

        inicio = self.convertir_fecha(
            bloqueo["fecha_inicio"]
        )

        termino = self.convertir_fecha(
            bloqueo["fecha_termino"]
        )

        if ahora >= termino:

            return "Finalizado", GRIS

        if ahora >= inicio:

            return "En curso", NARANJA

        return "Programado", VERDE

    # =====================================
    # BUSCADOR Y FILTROS
    # =====================================

    def programar_busqueda(self, *args):

        if self.evento_busqueda is not None:

            self.evento_busqueda.cancel()

        self.evento_busqueda = Clock.schedule_once(
            self.ejecutar_busqueda,
            0.25
        )

    def ejecutar_busqueda(self, dt):

        self.evento_busqueda = None

        self.filtrar_bloqueos()

    def filtrar_bloqueos(self, *args):

        if self.cargando:
            return

        busqueda = (
            self.buscador.text.strip().casefold()
        )

        ahora = datetime.now(timezone.utc)

        filtrados = []

        for bloqueo in self.bloqueos:

            if (
                not bloqueo["activo"]
                and not self.check_inactivos.active
            ):
                continue

            termino = self.convertir_fecha(
                bloqueo["fecha_termino"]
            )

            if (
                termino <= ahora
                and not self.check_pasados.active
            ):
                continue

            recurso = self.nombre_recurso(
                bloqueo
            ).casefold()

            motivo = (
                bloqueo.get("motivo") or ""
            ).casefold()

            estado, _ = self.obtener_estado(
                bloqueo
            )

            if (
                busqueda in recurso
                or busqueda in motivo
                or busqueda in estado.casefold()
            ):

                filtrados.append(bloqueo)

        filtrados.sort(
            key=lambda b: (
                self.convertir_fecha(
                    b["fecha_termino"]
                ) <= ahora,
                self.convertir_fecha(
                    b["fecha_inicio"]
                )
            )
        )

        self.mostrar_bloqueos(filtrados)

    # =====================================
    # TARJETAS
    # =====================================

    def mostrar_bloqueos(self, bloqueos):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = (
            f"Bloqueos: {len(bloqueos)} "
            f"de {len(self.bloqueos)}"
        )

        if not bloqueos:

            self.lista.add_widget(
                MDLabel(
                    text="No se encontraron bloqueos.",
                    halign="center",
                    size_hint_y=None,
                    height=dp(60)
                )
            )
            return

        for bloqueo in bloqueos:

            estado, _ = self.obtener_estado(
                bloqueo
            )

            clave = (
                bloqueo["id_bloqueo"],
                estado
            )

            if clave not in self.tarjetas:

                self.tarjetas[clave] = (
                    self.crear_tarjeta(bloqueo)
                )

            self.lista.add_widget(
                self.tarjetas[clave]
            )

    def crear_tarjeta(self, bloqueo):

        estado, color = self.obtener_estado(
            bloqueo
        )

        terminado = (
            self.convertir_fecha(
                bloqueo["fecha_termino"]
            ) <= datetime.now(timezone.utc)
        )

        mostrar_accion = (
            self.puede_editar()
            and not terminado
        )

        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(
                180 if mostrar_accion else 140
            ),
            padding=dp(12),
            spacing=dp(4),
            radius=[dp(12)]
        )

        tarjeta.add_widget(
            MDLabel(
                text=self.nombre_recurso(
                    bloqueo
                ),
                bold=True
            )
        )

        inicio = self.formatear_fecha(
            bloqueo["fecha_inicio"]
        )

        termino = self.formatear_fecha(
            bloqueo["fecha_termino"]
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"Inicio: {inicio}"
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"Término: {termino}"
            )
        )

        motivo = (
            bloqueo.get("motivo")
            or "Sin motivo especificado"
        )

        if len(motivo) > 90:

            motivo = motivo[:87] + "..."

        tarjeta.add_widget(
            MDLabel(text=motivo)
        )

        tarjeta.add_widget(
            MDLabel(
                text=estado,
                theme_text_color="Custom",
                text_color=color
            )
        )

        if mostrar_accion:

            boton = MDButton(
                MDButtonText(
                    text=(
                        "Desactivar"
                        if bloqueo["activo"]
                        else "Reactivar"
                    )
                ),
                style="text"
            )

            boton.bind(
                on_release=lambda *args:
                    self.cambiar_estado_bloqueo(
                        bloqueo
                    )
            )

            tarjeta.add_widget(boton)

        return tarjeta

    # =====================================
    # OPERACIONES PROVISIONALES
    # =====================================

    def nuevo_bloqueo(self, *args):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando_estado
        ):
            return

        self.manager.current = "formulario_bloqueo"

    def cambiar_estado_bloqueo(self, bloqueo):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando_estado
        ):
            return

        termino = self.convertir_fecha(
            bloqueo["fecha_termino"]
        )

        if termino <= datetime.now(timezone.utc):

            mostrar_dialogo(
                "Información",
                "Este bloqueo ya finalizó."
            )
            return

        accion = (
            "Desactivar"
            if bloqueo["activo"]
            else "Reactivar"
        )

        recurso = self.nombre_recurso(bloqueo)

        inicio = self.formatear_fecha(
            bloqueo["fecha_inicio"]
        )

        termino = self.formatear_fecha(
            bloqueo["fecha_termino"]
        )

        cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        confirmar = MDButton(
            MDButtonText(text=accion),
            style="text"
        )

        cancelar.bind(
            on_release=lambda *args:
                self.dialogo.dismiss()
        )

        confirmar.bind(
            on_release=lambda *args:
                self.confirmar_cambio_estado(bloqueo)
        )

        explicacion = (
            "Se eliminará esta restricción de disponibilidad."
            if bloqueo["activo"]
            else "Se volverá a aplicar esta restricción."
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text=f"{accion} bloqueo"
            ),
            MDDialogSupportingText(
                text=(
                    f"{recurso}\n\n"
                    f"Inicio: {inicio}\n"
                    f"Término: {termino}\n\n"
                    f"{explicacion}\n\n"
                    "¿Deseas continuar?"
                )
            ),
            MDDialogButtonContainer(
                cancelar,
                confirmar
            )
        )

        self.dialogo.open()
        
    def confirmar_cambio_estado(self, bloqueo):

        if (
            self.procesando_estado
            or self.cargando
            or not self.puede_editar()
        ):
            return

        if self.dialogo is not None:

            self.dialogo.dismiss()
            self.dialogo = None

        self.procesando_estado = True
        self.boton_crear.disabled = True

        app = MDApp.get_running_app()

        id_establecimiento = self.id_establecimiento

        id_bloqueo = bloqueo["id_bloqueo"]

        version = self.version_carga

        funcion = (
            desactivar_bloqueo
            if bloqueo["activo"]
            else reactivar_bloqueo
        )

        ejecutar_tarea(
            tarea=lambda: funcion(
                app.sesion,
                id_establecimiento,
                id_bloqueo
            ),
            al_completar=lambda respuesta:
                self.resultado_cambio_estado(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_cambio_estado(
                    mensaje,
                    version
                )
        )


    def resultado_cambio_estado(self, respuesta, version):

        self.procesando_estado = False

        if not self.carga_vigente(version):
            return

        self.boton_crear.disabled = (
            not self.puede_editar()
        )

        if respuesta is None:

            mostrar_dialogo(
                "Error",
                "No existe una sesión activa."
            )
            return

        if respuesta.status_code in (200, 204):

            self.cargar_bloqueos()

            mostrar_dialogo(
                "Operación exitosa",
                "El estado del bloqueo se actualizó correctamente."
            )
            return

        mensajes = {
            401: "La sesión no es válida.",
            403: "No tienes permisos.",
            404: "No se encontró el bloqueo.",
            409: "Existe un conflicto que impide cambiar el estado.",
            422: "La solicitud no es válida.",
            429: "Demasiadas solicitudes."
        }

        mensaje = mensajes.get(
            respuesta.status_code,
            "No se pudo actualizar el bloqueo."
        )

        try:

            detalle = respuesta.json().get("detail")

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


        mostrar_dialogo("Error", mensaje)


    def error_cambio_estado(self, mensaje, version):

        self.procesando_estado = False

        if not self.carga_vigente(version):
            return

        self.boton_crear.disabled = (
            not self.puede_editar()
        )

        mostrar_dialogo("Error", mensaje)

