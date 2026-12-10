from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivy.metrics import dp

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard

from kivymd.uix.button import (
    MDButton,
    MDButtonText,
    MDIconButton
)

from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea

from services.establecimiento_service import (
    obtener_establecimientos_inactivos,
    reactivar_establecimiento
)


# Color principal definido en views.estilos.

GRIS = (0.5, 0.5, 0.5, 1)


class EstablecimientosInactivosScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.establecimientos = []

        self.cargando = False
        self.procesando = False
        self.version_carga = 0

        self.dialogo = None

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

        header.add_widget(
            self.boton_volver
        )

        header.add_widget(
            MDLabel(
                text="Establecimientos inactivos",
                halign="center",
                bold=True,
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        self.boton_actualizar = MDIconButton(
            icon="refresh",
            theme_icon_color="Custom",
            icon_color=BLANCO,
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5}
        )

        self.boton_actualizar.bind(
            on_release=self.actualizar
        )

        header.add_widget(
            self.boton_actualizar
        )

        layout.add_widget(header)

        # =====================================
        # INFORMACIÓN
        # =====================================

        informacion = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(95),
            padding=dp(12),
            spacing=dp(4)
        )

        informacion.add_widget(
            MDLabel(
                text=(
                    "Aquí puedes recuperar los establecimientos "
                    "que has desactivado anteriormente."
                ),
                halign="center",
                theme_text_color="Secondary"
            )
        )

        self.lbl_cantidad = MDLabel(
            text="Establecimientos: 0",
            halign="center",
            bold=True,
            size_hint_y=None,
            height=dp(26)
        )

        informacion.add_widget(
            self.lbl_cantidad
        )

        layout.add_widget(informacion)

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
            padding=dp(12),
            spacing=dp(10)
        )

        scroll.add_widget(self.lista)

        layout.add_widget(scroll)

        self.add_widget(layout)

    # =====================================
    # NAVEGACIÓN
    # =====================================

    def on_pre_enter(self, *args):

        self.establecimientos = []

        self.cargar_establecimientos()

    def on_leave(self, *args):

        self.version_carga += 1

        self.cerrar_dialogo()

    def volver(self, *args):

        if self.procesando:
            return

        self.manager.current = (
            "mis_establecimientos"
        )

    def actualizar(self, *args):

        if self.cargando or self.procesando:
            return

        self.cargar_establecimientos()

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current
            == "establecimientos_inactivos"
        )

    # =====================================
    # CONSULTAR ESTABLECIMIENTOS
    # =====================================

    def cargar_establecimientos(self):

        app = MDApp.get_running_app()

        self.version_carga += 1

        version = self.version_carga

        self.cargando = True

        self.actualizar_controles()

        self.mostrar_mensaje(
            "Cargando establecimientos..."
        )

        ejecutar_tarea(
            tarea=lambda:
                obtener_establecimientos_inactivos(
                    app.sesion
                ),

            al_completar=lambda respuesta:
                self.resultado_establecimientos(
                    respuesta,
                    version
                ),

            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_establecimientos(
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
                "No se pudieron cargar los establecimientos.",
                version
            )

            return

        datos = respuesta.json()

        if not isinstance(datos, list):

            self.error_carga(
                "La respuesta del servidor no es válida.",
                version
            )

            return

        establecimientos = []

        for elemento in datos:

            if not isinstance(elemento, dict):
                continue

            establecimiento = elemento.get(
                "establecimiento",
                elemento
            )

            if not isinstance(
                establecimiento,
                dict
            ):
                continue

            if "id_establecimiento" not in establecimiento:
                continue

            establecimientos.append(
                establecimiento
            )

        self.establecimientos = sorted(
            establecimientos,
            key=lambda e: e.get(
                "nombre",
                ""
            ).casefold()
        )

        self.cargando = False

        self.actualizar_controles()

        self.mostrar_establecimientos()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.establecimientos = []

        self.actualizar_controles()

        self.mostrar_mensaje(mensaje)

        reintentar = MDButton(
            MDButtonText(text="Reintentar"),
            style="outlined",
            pos_hint={"center_x": 0.5}
        )

        reintentar.bind(
            on_release=self.actualizar
        )

        self.lista.add_widget(reintentar)

    def mostrar_mensaje(self, mensaje):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = (
            "Establecimientos: —"
        )

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                size_hint_y=None,
                height=dp(60)
            )
        )

    # =====================================
    # MOSTRAR ESTABLECIMIENTOS
    # =====================================

    def mostrar_establecimientos(self):

        self.lista.clear_widgets()

        cantidad = len(self.establecimientos)

        self.lbl_cantidad.text = (
            f"Establecimientos: {cantidad}"
        )

        if not self.establecimientos:

            self.mostrar_lista_vacia()

            return

        for establecimiento in self.establecimientos:

            tarjeta = self.crear_tarjeta(
                establecimiento
            )

            self.lista.add_widget(tarjeta)

    def mostrar_lista_vacia(self):

        contenedor = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(230),
            padding=dp(15),
            spacing=dp(10)
        )

        contenedor.add_widget(
            MDIconButton(
                icon="store-outline",
                theme_font_size="Custom",
                font_size="48sp",
                theme_icon_color="Custom",
                icon_color=GRIS,
                size_hint=(None, None),
                size=(dp(64), dp(64)),
                pos_hint={"center_x": 0.5}
            )
        )

        contenedor.add_widget(
            MDLabel(
                text="No hay establecimientos inactivos",
                halign="center",
                bold=True
            )
        )

        contenedor.add_widget(
            MDLabel(
                text=(
                    "Los establecimientos que desactives "
                    "aparecerán en esta sección."
                ),
                halign="center",
                theme_text_color="Secondary"
            )
        )

        self.lista.add_widget(contenedor)

    # =====================================
    # TARJETAS
    # =====================================

    def crear_tarjeta(self, establecimiento):

        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(175),
            padding=dp(12),
            spacing=dp(6),
            radius=[dp(12)]
        )

        tarjeta.add_widget(
            MDLabel(
                text=establecimiento.get(
                    "nombre",
                    "Sin nombre"
                ),
                bold=True,
                size_hint_y=None,
                height=dp(30)
            )
        )

        ciudad = (
            establecimiento.get("ciudad")
            or "Sin ciudad"
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"{ciudad} · Propietario",
                size_hint_y=None,
                height=dp(26),
                theme_text_color="Secondary"
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text="Inactivo · No publicado",
                size_hint_y=None,
                height=dp(26),
                theme_text_color="Custom",
                text_color=GRIS
            )
        )

        boton = MDButton(
            MDButtonText(
                text="Reactivar establecimiento",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_x": 0.5},
            disabled=self.procesando
        )

        boton.bind(
            on_release=lambda *args:
                self.confirmar_reactivacion(
                    establecimiento
                )
        )

        tarjeta.add_widget(boton)

        return tarjeta

    # =====================================
    # CONFIRMAR REACTIVACIÓN
    # =====================================

    def confirmar_reactivacion(
        self,
        establecimiento
    ):

        if (
            self.cargando
            or self.procesando
            or self.dialogo is not None
        ):
            return

        nombre = establecimiento.get(
            "nombre",
            "Establecimiento"
        )

        cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        confirmar = MDButton(
            MDButtonText(text="Reactivar"),
            style="text"
        )

        cancelar.bind(
            on_release=self.cerrar_dialogo
        )

        confirmar.bind(
            on_release=lambda *args:
                self.ejecutar_reactivacion(
                    establecimiento
                )
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text="Reactivar establecimiento"
            ),

            MDDialogSupportingText(
                text=(
                    f"Establecimiento: {nombre}\n\n"
                    "Volverás a tener acceso a su panel "
                    "de administración.\n\n"
                    "Deberás publicarlo nuevamente "
                    "para que sea visible en Turtly.\n\n"
                    "¿Deseas continuar?"
                )
            ),

            MDDialogButtonContainer(
                cancelar,
                confirmar
            )
        )

        self.dialogo.bind(
            on_dismiss=self.dialogo_cerrado
        )

        self.dialogo.open()

    def cerrar_dialogo(self, *args):

        if self.dialogo is not None:

            dialogo = self.dialogo

            self.dialogo = None

            dialogo.dismiss()

    def dialogo_cerrado(self, instancia, *args):

        if self.dialogo is instancia:

            self.dialogo = None

    # =====================================
    # REACTIVAR ESTABLECIMIENTO
    # =====================================

    def ejecutar_reactivacion(
        self,
        establecimiento
    ):

        if self.cargando or self.procesando:
            return

        self.cerrar_dialogo()

        app = MDApp.get_running_app()

        id_establecimiento = establecimiento[
            "id_establecimiento"
        ]

        version = self.version_carga

        self.procesando = True

        self.actualizar_controles()

        self.mostrar_mensaje(
            "Reactivando establecimiento..."
        )

        ejecutar_tarea(
            tarea=lambda:
                reactivar_establecimiento(
                    app.sesion,
                    id_establecimiento
                ),

            al_completar=lambda respuesta:
                self.resultado_reactivacion(
                    respuesta,
                    version
                ),

            al_error=lambda mensaje:
                self.error_reactivacion(
                    mensaje,
                    version
                )
        )

    # =====================================
    # RESULTADO
    # =====================================

    def resultado_reactivacion(
        self,
        respuesta,
        version
    ):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.actualizar_controles()

        if (
            respuesta is not None
            and respuesta.status_code == 200
        ):

            self.manager.current = (
                "mis_establecimientos"
            )

            mostrar_dialogo(
                "Establecimiento reactivado",
                (
                    "El establecimiento está activo nuevamente.\n\n"
                    "Puedes seleccionarlo desde Mis establecimientos "
                    "y publicarlo cuando esté preparado."
                )
            )

            return

        mensaje = (
            "No se pudo reactivar el establecimiento."
        )

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "Solo el propietario puede reactivar.",
                404: "Establecimiento no encontrado.",
                409: "Existe un conflicto con el establecimiento.",
                422: "La operación no es válida.",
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

            except ValueError:
                pass

            print("HTTP:", respuesta.status_code)
            print("Respuesta:", respuesta.text)

        self.cargar_establecimientos()

        mostrar_dialogo("Error", mensaje)

    def error_reactivacion(self, mensaje, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.cargar_establecimientos()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # CONTROLES
    # =====================================

    def actualizar_controles(self):

        self.boton_actualizar.disabled = (
            self.cargando or self.procesando
        )

        self.boton_volver.disabled = (
            self.procesando
        )