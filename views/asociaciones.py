from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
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
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)

from kivy.metrics import dp
from kivy.clock import Clock

from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo
from services.lecturas_offline import mensaje_copia
from services.tareas import ejecutar_tarea

from services.asociacion_service import (
    obtener_asociaciones,
    desactivar_asociacion,
    reactivar_asociacion
)


# Color principal definido en views.estilos.

class AsociacionesScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.asociaciones = []
        self.tarjetas = {}
        self.botones_filtro = {}

        self.filtro_estado = "todos"
        self.id_establecimiento = None
        self.rol = None
        self.version_carga = 0
        self.evento_busqueda = None
        self.procesando = False
        self.dialogo = None

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # ENCABEZADO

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

        titulos.add_widget(self.lbl_establecimiento)

        titulos.add_widget(
            MDLabel(
                text="Asociaciones",
                halign="center",
                bold=True,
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
            text="Asociaciones: 0",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        header.add_widget(self.lbl_cantidad)

        layout.add_widget(header)

        # BUSCADOR Y BOTÓN CREAR

        controles = MDBoxLayout(
            size_hint_y=None,
            height=dp(72),
            padding=dp(10),
            spacing=dp(8)
        )

        self.buscador = MDTextField(
            MDTextFieldHintText(
                text="Buscar asociación"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined"
        )

        self.buscador.bind(
            text=self.programar_busqueda
        )

        controles.add_widget(self.buscador)

        self.boton_crear = MDButton(
            MDButtonText(text="+ Nueva"),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_y": 0.5}
        )

        self.boton_crear.bind(
            on_release=self.nueva_asociacion
        )

        controles.add_widget(self.boton_crear)

        layout.add_widget(controles)

        # FILTROS

        filtros = MDBoxLayout(
            size_hint_y=None,
            height=dp(44),
            padding=[dp(10), 0, dp(10), 0],
            spacing=dp(5)
        )

        for titulo, estado in [
            ("Todos", "todos"),
            ("Activos", "activos"),
            ("Inactivos", "inactivos")
        ]:

            seleccionado = estado == "todos"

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
                on_release=lambda *args, e=estado:
                    self.cambiar_filtro(e)
            )

            self.botones_filtro[estado] = (
                boton,
                texto
            )

            filtros.add_widget(boton)

        layout.add_widget(filtros)

        # LISTADO

        scroll = MDScrollView()

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(10),
            spacing=dp(10)
        )

        scroll.add_widget(self.lista)

        layout.add_widget(scroll)

        layout.add_widget(
            BarraNavegacion(
                pantalla_actual="gestion"
            )
        )

        self.add_widget(layout)

    # NAVEGACIÓN Y PERMISOS

    def puede_editar(self):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False

        return self.rol in (
            "propietario",
            "administrador"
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

        self.boton_crear.disabled = (
            not self.puede_editar()
        )

        self.asociaciones = []
        self.tarjetas.clear()

        self.buscador.text = ""

        self.cargar_asociaciones()

    def on_leave(self, *args):

        self.version_carga += 1

        if self.evento_busqueda is not None:

            self.evento_busqueda.cancel()
            self.evento_busqueda = None

    # CONSULTA

    def cargar_asociaciones(self):

        app = MDApp.get_running_app()

        self.version_carga += 1

        version = self.version_carga

        id_establecimiento = self.id_establecimiento

        self.asociaciones = []

        self.lista.clear_widgets()
        self.tarjetas.clear()

        self.mostrar_mensaje(
            "Cargando asociaciones..."
        )

        ejecutar_tarea(
            tarea=lambda: obtener_asociaciones(
                app.sesion,
                id_establecimiento,
                incluir_inactivas=True
            ),
            al_completar=lambda respuesta:
                self.resultado_asociaciones(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_asociaciones(
                    mensaje,
                    version
                )
        )

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "asociaciones"
        )

    def resultado_asociaciones(
        self,
        respuesta,
        version
    ):

        if not self.carga_vigente(version):
            return

        if respuesta is None:

            self.error_asociaciones(
                "No existe una sesión activa.",
                version
            )
            return

        if respuesta.status_code != 200:

            self.error_asociaciones(
                mensaje_copia(respuesta, "No se pudieron cargar las asociaciones."),
                version
            )
            return

        self.asociaciones = respuesta.json()

        self.tarjetas.clear()

        self.filtrar_asociaciones()

    def error_asociaciones(
        self,
        mensaje,
        version
    ):

        if not self.carga_vigente(version):
            return

        self.lista.clear_widgets()

        self.mostrar_mensaje(mensaje)

    def mostrar_mensaje(self, mensaje):

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                size_hint_y=None,
                height=dp(60)
            )
        )

    # BUSCADOR Y FILTROS

    def programar_busqueda(self, *args):

        if self.evento_busqueda is not None:
            self.evento_busqueda.cancel()

        self.evento_busqueda = Clock.schedule_once(
            self.ejecutar_busqueda,
            0.25
        )

    def ejecutar_busqueda(self, dt):

        self.evento_busqueda = None

        self.filtrar_asociaciones()

    def cambiar_filtro(self, estado):

        if estado == self.filtro_estado:
            return

        self.filtro_estado = estado

        for clave, (boton, texto) in self.botones_filtro.items():

            seleccionado = clave == estado

            boton.md_bg_color = (
                AZUL if seleccionado else BLANCO
            )

            texto.text_color = (
                BLANCO if seleccionado else AZUL
            )

        self.filtrar_asociaciones()

    def filtrar_asociaciones(self, *args):

        busqueda = (
            self.buscador.text.strip().casefold()
        )

        filtradas = []

        for asociacion in self.asociaciones:

            activo = asociacion["activo"]

            if self.filtro_estado == "activos" and not activo:
                continue

            if self.filtro_estado == "inactivos" and activo:
                continue

            recurso = asociacion["recurso"]["nombre"]

            servicio = asociacion["servicio"]["nombre"]

            if (
                busqueda in recurso.casefold()
                or busqueda in servicio.casefold()
            ):

                filtradas.append(asociacion)

        self.mostrar_asociaciones(filtradas)

    # TARJETAS

    def mostrar_asociaciones(self, asociaciones):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = (
            f"Asociaciones: {len(asociaciones)} "
            f"de {len(self.asociaciones)}"
        )

        if not asociaciones:

            self.mostrar_mensaje(
                "No se encontraron asociaciones."
            )
            return

        for asociacion in asociaciones:

            clave = (
                asociacion["id_recurso"],
                asociacion["id_servicio"]
            )

            if clave not in self.tarjetas:

                self.tarjetas[clave] = (
                    self.crear_tarjeta(asociacion)
                )

            self.lista.add_widget(
                self.tarjetas[clave]
            )

    def crear_tarjeta(self, asociacion):

        recurso = asociacion["recurso"]
        servicio = asociacion["servicio"]
        activo = asociacion["activo"]

        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(145 if self.puede_editar() else 105),
            padding=dp(12),
            spacing=dp(4),
            radius=[dp(12)]
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"Recurso: {recurso['nombre']}",
                bold=True
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"Servicio: {servicio['nombre']}"
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text="Activa" if activo else "Inactiva",
                theme_text_color="Custom",
                text_color=(
                    (0.1, 0.6, 0.3, 1)
                    if activo
                    else (0.5, 0.5, 0.5, 1)
                )
            )
        )

        if self.puede_editar():

            boton = MDButton(
                MDButtonText(
                    text="Desactivar" if activo else "Reactivar"
                ),
                style="text"
            )

            boton.bind(
                on_release=lambda *args:
                    self.cambiar_estado(asociacion)
            )

            tarjeta.add_widget(boton)

        return tarjeta

    # CREAR ASOCIACIÓN

    def nueva_asociacion(self, *args):

        if self.puede_editar() and not self.procesando:

            self.manager.current = (
                "formulario_asociacion"
            )

    # DESACTIVAR Y REACTIVAR

    def cambiar_estado(self, asociacion):

        if not self.puede_editar() or self.procesando:
            return

        accion = (
            "Desactivar"
            if asociacion["activo"]
            else "Reactivar"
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
                self.confirmar_estado(asociacion)
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text=f"{accion} asociación"
            ),
            MDDialogSupportingText(
                text=(
                    f"Recurso: {asociacion['recurso']['nombre']}\n"
                    f"Servicio: {asociacion['servicio']['nombre']}"
                )
            ),
            MDDialogButtonContainer(
                cancelar,
                confirmar
            )
        )

        self.dialogo.open()

    def confirmar_estado(self, asociacion):

        if self.procesando or not self.puede_editar():
            return

        self.dialogo.dismiss()

        self.procesando = True

        app = MDApp.get_running_app()

        version = self.version_carga

        id_establecimiento = self.id_establecimiento

        funcion = (
            desactivar_asociacion
            if asociacion["activo"]
            else reactivar_asociacion
        )

        ejecutar_tarea(
            tarea=lambda: funcion(
                app.sesion,
                id_establecimiento,
                asociacion["id_recurso"],
                asociacion["id_servicio"]
            ),
            al_completar=lambda respuesta:
                self.resultado_estado(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_estado(
                    mensaje,
                    version
                )
        )

    def resultado_estado(self, respuesta, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        if respuesta is not None and respuesta.status_code in (200, 204):

            self.cargar_asociaciones()

            mostrar_dialogo(
                "Operación exitosa",
                "Se actualizó la asociación."
            )
            return

        mensaje = "No se pudo actualizar la asociación."

        if respuesta is not None:

            try:

                detalle = respuesta.json().get("detail")

                if isinstance(detalle, str):
                    mensaje = detalle

            except ValueError:
                pass

        mostrar_dialogo("Error", mensaje)

    def error_estado(self, mensaje, version):

        self.procesando = False

        if self.carga_vigente(version):

            mostrar_dialogo("Error", mensaje)
