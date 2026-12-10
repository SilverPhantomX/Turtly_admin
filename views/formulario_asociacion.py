from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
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
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)

from kivy.metrics import dp

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea

from services.recurso_service import obtener_recursos
from services.servicio_service import obtener_servicios

from services.asociacion_service import (
    crear_asociacion,
    crear_asociaciones_masivas
)


# Color principal definido en views.estilos.

class FormularioAsociacionScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.recursos = []
        self.servicios = []

        self.ids_recursos = set()
        self.ids_servicios = set()

        self.procesando = False
        self.cargando = False
        self.version_carga = 0

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # ENCABEZADO

        header = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL
        )

        self.boton_volver = MDIconButton(
            icon="arrow-left",
            theme_icon_color="Custom",
            icon_color=BLANCO,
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

        titulos.add_widget(self.lbl_establecimiento)

        titulos.add_widget(
            MDLabel(
                text="Nueva asociación",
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
                width=dp(48)
            )
        )

        layout.add_widget(header)

        # CONTENIDO

        contenido = MDBoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(8)
        )

        # RECURSOS

        self.lbl_recursos = MDLabel(
            text="Recursos seleccionados: 0",
            bold=True,
            size_hint_y=None,
            height=dp(28)
        )

        contenido.add_widget(self.lbl_recursos)

        self.buscador_recursos = MDTextField(
            MDTextFieldHintText(
                text="Buscar recurso"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            size_hint_y=None,
            height=dp(56)
        )

        self.buscador_recursos.bind(
            text=self.mostrar_recursos
        )

        contenido.add_widget(
            self.buscador_recursos
        )

        self.lista_recursos = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True
        )

        scroll_recursos = MDScrollView()

        scroll_recursos.add_widget(
            self.lista_recursos
        )

        contenido.add_widget(scroll_recursos)

        # SERVICIOS

        self.lbl_servicios = MDLabel(
            text="Servicios seleccionados: 0",
            bold=True,
            size_hint_y=None,
            height=dp(28)
        )

        contenido.add_widget(self.lbl_servicios)

        self.buscador_servicios = MDTextField(
            MDTextFieldHintText(
                text="Buscar servicio"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            size_hint_y=None,
            height=dp(56)
        )

        self.buscador_servicios.bind(
            text=self.mostrar_servicios
        )

        contenido.add_widget(
            self.buscador_servicios
        )

        self.lista_servicios = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True
        )

        scroll_servicios = MDScrollView()

        scroll_servicios.add_widget(
            self.lista_servicios
        )

        contenido.add_widget(scroll_servicios)

        # RESUMEN

        self.lbl_resumen = MDLabel(
            text="0 combinaciones seleccionadas",
            halign="center",
            bold=True,
            size_hint_y=None,
            height=dp(35),
            theme_text_color="Custom",
            text_color=AZUL
        )

        contenido.add_widget(self.lbl_resumen)

        layout.add_widget(contenido)

        # FOOTER

        footer = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL
        )

        footer.add_widget(MDBoxLayout())

        self.boton_guardar = MDButton(
            MDButtonText(
                text="Guardar asociaciones",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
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

        self.actualizar_resumen()

    # CARGAR DATOS

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        establecimiento = membresia["establecimiento"]

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.limpiar()

        self.cargar_datos()

    def on_leave(self, *args):

        self.version_carga += 1

    def cargar_datos(self):

        app = MDApp.get_running_app()

        id_establecimiento = app.establecimiento_actual[
            "establecimiento"
        ]["id_establecimiento"]

        self.version_carga += 1

        version = self.version_carga

        self.cargando = True

        self.actualizar_resumen()

        def tarea():

            recursos = obtener_recursos(
                app.sesion,
                id_establecimiento
            )

            servicios = obtener_servicios(
                app.sesion,
                id_establecimiento
            )

            return recursos, servicios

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

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "formulario_asociacion"
        )

    def resultado_datos(self, respuestas, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        recursos, servicios = respuestas

        if (
            recursos is None
            or servicios is None
            or recursos.status_code != 200
            or servicios.status_code != 200
        ):

            self.actualizar_resumen()

            mostrar_dialogo(
                "Error",
                "No se pudieron cargar los recursos y servicios."
            )
            return

        self.recursos = [
            r for r in recursos.json()
            if r["activo"]
        ]

        self.servicios = [
            s for s in servicios.json()
            if s["activo"]
        ]

        self.mostrar_recursos()
        self.mostrar_servicios()

        self.actualizar_resumen()

    def error_datos(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.actualizar_resumen()

        mostrar_dialogo("Error", mensaje)

    # MOSTRAR OPCIONES

    def mostrar_recursos(self, *args):

        self.lista_recursos.clear_widgets()

        busqueda = (
            self.buscador_recursos.text
            .strip().casefold()
        )

        for recurso in self.recursos:

            if busqueda not in recurso["nombre"].casefold():
                continue

            fila = self.crear_opcion(
                recurso["nombre"],
                recurso["id_recurso"],
                "recurso"
            )

            self.lista_recursos.add_widget(fila)

    def mostrar_servicios(self, *args):

        self.lista_servicios.clear_widgets()

        busqueda = (
            self.buscador_servicios.text
            .strip().casefold()
        )

        for servicio in self.servicios:

            if busqueda not in servicio["nombre"].casefold():
                continue

            fila = self.crear_opcion(
                servicio["nombre"],
                servicio["id_servicio"],
                "servicio"
            )

            self.lista_servicios.add_widget(fila)

    def crear_opcion(self, nombre, identificador, tipo):

        fila = MDBoxLayout(
            size_hint_y=None,
            height=dp(44),
            spacing=dp(6)
        )

        seleccionados = (
            self.ids_recursos
            if tipo == "recurso"
            else self.ids_servicios
        )

        checkbox = MDCheckbox(
            size_hint=(None, None),
            size=(dp(44), dp(44)),
            active=identificador in seleccionados,
            disabled=self.procesando
        )

        checkbox.bind(
            active=lambda instancia, activo:
                self.cambiar_seleccion(
                    identificador,
                    tipo,
                    activo
                )
        )

        fila.add_widget(checkbox)

        fila.add_widget(
            MDLabel(text=nombre)
        )

        return fila

    # SELECCIÓN

    def cambiar_seleccion(
        self,
        identificador,
        tipo,
        activo
    ):

        if self.procesando:
            return

        seleccionados = (
            self.ids_recursos
            if tipo == "recurso"
            else self.ids_servicios
        )

        if activo:

            seleccionados.add(identificador)

        else:

            seleccionados.discard(identificador)

        self.actualizar_resumen()

    def actualizar_resumen(self):

        cantidad_recursos = len(self.ids_recursos)

        cantidad_servicios = len(self.ids_servicios)

        total = cantidad_recursos * cantidad_servicios

        self.lbl_recursos.text = (
            f"Recursos seleccionados: {cantidad_recursos}"
        )

        self.lbl_servicios.text = (
            f"Servicios seleccionados: {cantidad_servicios}"
        )

        self.lbl_resumen.text = (
            f"{total} combinaciones seleccionadas"
        )

        self.boton_guardar.disabled = (
            total == 0
            or self.procesando
            or self.cargando
        )

    # GUARDAR

    def guardar(self, *args):

        if self.procesando or self.cargando:
            return

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        if membresia["rol"] not in (
            "propietario",
            "administrador"
        ):

            mostrar_dialogo(
                "Error",
                "No tienes permisos."
            )
            return

        recursos = sorted(self.ids_recursos)

        servicios = sorted(self.ids_servicios)

        if not recursos or not servicios:

            mostrar_dialogo(
                "Error",
                "Selecciona al menos un recurso y un servicio."
            )
            return

        if len(recursos) > 100 or len(servicios) > 20:

            mostrar_dialogo(
                "Error",
                "Puedes seleccionar hasta 100 recursos y 20 servicios."
            )
            return

        id_establecimiento = membresia[
            "establecimiento"
        ]["id_establecimiento"]

        if len(recursos) == 1 and len(servicios) == 1:

            tarea = lambda: crear_asociacion(
                app.sesion,
                id_establecimiento,
                recursos[0],
                servicios[0]
            )

        else:

            tarea = lambda: crear_asociaciones_masivas(
                app.sesion,
                id_establecimiento,
                recursos,
                servicios
            )

        self.cambiar_estado(True)

        ejecutar_tarea(
            tarea=tarea,
            al_completar=self.resultado_guardado,
            al_error=self.error_guardado
        )

    def resultado_guardado(self, respuesta):

        self.cambiar_estado(False)

        if respuesta is not None and respuesta.status_code in (200, 201):

            self.limpiar()

            self.manager.current = "asociaciones"

            mostrar_dialogo(
                "Operación exitosa",
                "La solicitud de asociaciones se completó correctamente."
            )
            return

        mensaje = (
            "No se pudieron guardar las asociaciones."
        )

        if respuesta is not None:

            print("HTTP:", respuesta.status_code)
            print("Respuesta:", respuesta.text)

            try:

                detalle = respuesta.json().get("detail")

                if isinstance(detalle, str):

                    mensaje = detalle

            except ValueError:
                pass

        mostrar_dialogo("Error", mensaje)

    def error_guardado(self, mensaje):

        self.cambiar_estado(False)

        mostrar_dialogo("Error", mensaje)

    def cambiar_estado(self, procesando):

        self.procesando = procesando

        self.boton_volver.disabled = procesando

        self.buscador_recursos.disabled = procesando
        self.buscador_servicios.disabled = procesando

        self.lista_recursos.disabled = procesando
        self.lista_servicios.disabled = procesando

        self.actualizar_resumen()

    # LIMPIAR Y VOLVER

    def limpiar(self):

        self.recursos = []
        self.servicios = []

        self.ids_recursos.clear()
        self.ids_servicios.clear()

        self.buscador_recursos.text = ""
        self.buscador_servicios.text = ""

        self.lista_recursos.clear_widgets()
        self.lista_servicios.clear_widgets()

        self.cargando = False

        self.actualizar_resumen()

    def volver(self, *args):

        if self.procesando:
            return

        self.limpiar()

        self.manager.current = "asociaciones"