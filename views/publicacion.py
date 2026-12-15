from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivy.metrics import dp

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from views.header import TituloEncabezado
from kivymd.uix.card import MDCard
from kivymd.uix.progressindicator import MDLinearProgressIndicator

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

from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo

from services.lecturas_offline import mensaje_copia
from services.tareas import ejecutar_tarea

from services.establecimiento_service import (
    obtener_requisitos_publicacion,
    publicar_establecimiento,
    despublicar_establecimiento
)


# Color principal definido en views.estilos.

VERDE = (0.1, 0.6, 0.3, 1)
GRIS = (0.5, 0.5, 0.5, 1)
NARANJA = (0.9, 0.5, 0.1, 1)


REQUISITOS = [
    (
        "categoria_activa",
        "Categoría activa",
        "El establecimiento tiene una categoría activa.",
        "editar_establecimiento"
    ),
    (
        "tiene_configuracion",
        "Configuración",
        "Tiene reglas de reservas configuradas.",
        "configuracion"
    ),
    (
        "tiene_recursos",
        "Recursos",
        "Tiene recursos disponibles.",
        "recursos"
    ),
    (
        "tiene_servicios",
        "Servicios",
        "Tiene servicios disponibles.",
        "servicios"
    ),
    (
        "tiene_asociaciones",
        "Asociaciones",
        "Tiene recursos asociados a servicios.",
        "asociaciones"
    ),
    (
        "tiene_horarios",
        "Horarios",
        "Tiene horarios de atención configurados.",
        "horarios"
    ),
    (
        "tiene_combinacion_reservable",
        "Combinación reservable",
        "Existe una combinación válida para reservar.",
        None
    )
]


class PublicacionScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.datos = {}

        self.id_establecimiento = None
        self.rol = None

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
                text="Publicación",
                bold=True,
                halign="center",
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        header.add_widget(titulos)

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

        # =====================================
        # ESTADO DE PUBLICACIÓN
        # =====================================

        tarjeta_estado = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(125),
            padding=dp(12),
            spacing=dp(6),
            radius=[dp(12)]
        )

        tarjeta_estado.add_widget(
            MDLabel(
                text="Estado del establecimiento",
                theme_text_color="Secondary"
            )
        )

        self.lbl_estado = MDLabel(
            text="Consultando...",
            bold=True,
            theme_font_size="Custom",
            font_size=dp(22),
            theme_text_color="Custom",
            text_color=GRIS
        )

        tarjeta_estado.add_widget(
            self.lbl_estado
        )

        self.lbl_descripcion_estado = MDLabel(
            text="",
            theme_text_color="Secondary"
        )

        tarjeta_estado.add_widget(
            self.lbl_descripcion_estado
        )

        contenido.add_widget(tarjeta_estado)

        # =====================================
        # PROGRESO
        # =====================================

        fila_progreso = MDBoxLayout(
            size_hint_y=None,
            height=dp(32)
        )

        fila_progreso.add_widget(
            MDLabel(
                text="Requisitos de publicación",
                bold=True
            )
        )

        self.lbl_progreso = MDLabel(
            text="0 de 7",
            halign="right",
            size_hint_x=None,
            width=dp(65)
        )

        fila_progreso.add_widget(
            self.lbl_progreso
        )

        contenido.add_widget(fila_progreso)

        self.barra_progreso = MDLinearProgressIndicator(
            value=0,
            max=100,
            size_hint_y=None,
            height=dp(6)
        )

        contenido.add_widget(
            self.barra_progreso
        )

        # =====================================
        # LISTA DE REQUISITOS
        # =====================================

        self.lista_requisitos = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(8)
        )

        contenido.add_widget(
            self.lista_requisitos
        )

        # =====================================
        # REQUISITOS PENDIENTES
        # =====================================

        self.lista_pendientes = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(6)
        )

        contenido.add_widget(
            self.lista_pendientes
        )

        # =====================================
        # BOTÓN PUBLICAR / DESPUBLICAR
        # =====================================

        self.texto_accion = MDButtonText(
            text="Publicar establecimiento",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        self.boton_accion = MDButton(
            self.texto_accion,
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_x": 0.5}
        )

        self.boton_accion.bind(
            on_release=self.confirmar_publicacion
        )

        contenido.add_widget(
            self.boton_accion
        )

        self.lbl_ayuda = MDLabel(
            text="",
            halign="center",
            adaptive_height=True,
            theme_text_color="Secondary"
        )

        contenido.add_widget(self.lbl_ayuda)

        scroll.add_widget(contenido)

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

        self.actualizar_controles()

    # =====================================
    # PERMISOS
    # =====================================

    def puede_editar(self):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False

        return self.rol in (
            "propietario",
            "administrador"
        )

    # =====================================
    # NAVEGACIÓN
    # =====================================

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

        self.rol = membresia["rol"]

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.datos = {}

        self.cargar_requisitos()

    def on_leave(self, *args):

        self.version_carga += 1

        self.cerrar_dialogo()

    def volver(self, *args):

        if self.procesando:
            return

        self.manager.current = "gestion"

    def navegar(self, destino):

        if self.cargando or self.procesando:
            return

        if destino is None:
            return

        if self.manager.has_screen(destino):

            self.manager.current = destino

        else:

            mostrar_dialogo(
                "Información",
                "La pantalla no está disponible."
            )

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "publicacion"
        )

    # =====================================
    # CONSULTAR REQUISITOS
    # =====================================

    def actualizar(self, *args):

        if self.cargando or self.procesando:
            return

        self.cargar_requisitos()

    def cargar_requisitos(self):

        app = MDApp.get_running_app()

        self.version_carga += 1
        version = self.version_carga

        id_establecimiento = (
            self.id_establecimiento
        )

        self.cargando = True

        self.lbl_estado.text = "Consultando..."
        self.lbl_estado.text_color = GRIS

        self.lbl_descripcion_estado.text = (
            "Obteniendo información del servidor."
        )

        self.lbl_progreso.text = "—"
        self.barra_progreso.value = 0

        self.lista_requisitos.clear_widgets()
        self.lista_pendientes.clear_widgets()

        self.actualizar_controles()

        ejecutar_tarea(
            tarea=lambda: obtener_requisitos_publicacion(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.resultado_requisitos(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_requisitos(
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
                mensaje_copia(respuesta, "No se pudieron consultar los requisitos."),
                version
            )
            return

        self.datos = respuesta.json()

        self.cargando = False

        self.sincronizar_publicacion(
            self.datos
        )

        self.mostrar_requisitos()

        self.actualizar_controles()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False
        self.datos = {}

        self.lbl_estado.text = (
            "Estado no disponible"
        )

        self.lbl_estado.text_color = GRIS

        self.lbl_descripcion_estado.text = (
            mensaje
        )

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # MOSTRAR ESTADO
    # =====================================

    def mostrar_requisitos(self):

        publicado = self.datos.get(
            "publicado",
            False
        )

        puede_publicar = self.datos.get(
            "puede_publicar",
            False
        )

        if publicado:

            self.lbl_estado.text = "Publicado"
            self.lbl_estado.text_color = VERDE

            self.lbl_descripcion_estado.text = (
                "El establecimiento está visible "
                "para los usuarios de Turtly."
            )

        else:

            self.lbl_estado.text = "No publicado"
            self.lbl_estado.text_color = GRIS

            self.lbl_descripcion_estado.text = (
                "El establecimiento no está visible "
                "para los usuarios de Turtly."
            )

        cumplidos = sum(
            1
            for clave, _, _, _ in REQUISITOS
            if self.datos.get(clave, False)
        )

        total = len(REQUISITOS)

        self.lbl_progreso.text = (
            f"{cumplidos} de {total}"
        )

        self.barra_progreso.value = (
            cumplidos / total * 100
        )

        self.lista_requisitos.clear_widgets()

        for requisito in REQUISITOS:

            self.lista_requisitos.add_widget(
                self.crear_requisito(requisito)
            )

        self.mostrar_pendientes()

        if publicado:

            self.lbl_ayuda.text = (
                "Puedes retirar temporalmente "
                "el establecimiento de Turtly."
            )

        elif puede_publicar:

            self.lbl_ayuda.text = (
                "El establecimiento cumple los "
                "requisitos para publicarse."
            )

        else:

            self.lbl_ayuda.text = (
                "Completa los requisitos pendientes "
                "antes de publicar."
            )

    # =====================================
    # TARJETAS DE REQUISITOS
    # =====================================

    def crear_requisito(self, requisito):

        clave, titulo, descripcion, destino = (
            requisito
        )

        cumplido = self.datos.get(
            clave,
            False
        )

        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="horizontal",
            size_hint_y=None,
            height=dp(76),
            padding=dp(6),
            spacing=dp(6),
            radius=[dp(10)]
        )

        icono = MDIconButton(
            icon=(
                "check-circle-outline"
                if cumplido
                else "alert-circle-outline"
            ),
            theme_icon_color="Custom",
            icon_color=(
                VERDE if cumplido else NARANJA
            ),
            pos_hint={"center_y": 0.5}
        )

        tarjeta.add_widget(icono)

        textos = MDBoxLayout(
            orientation="vertical",
            spacing=dp(2)
        )

        textos.add_widget(
            MDLabel(
                text=titulo,
                bold=True
            )
        )

        textos.add_widget(
            MDLabel(
                text=(
                    descripcion
                    if cumplido
                    else "Requisito pendiente"
                ),
                theme_font_size="Custom",
                font_size=dp(13),
                theme_text_color="Secondary"
            )
        )

        tarjeta.add_widget(textos)

        if (
            not cumplido
            and destino is not None
            and self.puede_editar()
        ):

            boton = MDIconButton(
                icon="chevron-right",
                theme_icon_color="Custom",
                icon_color=AZUL,
                pos_hint={"center_y": 0.5}
            )

            boton.bind(
                on_release=lambda *args, d=destino:
                    self.navegar(d)
            )

            tarjeta.add_widget(boton)

        return tarjeta

    # =====================================
    # MENSAJES PENDIENTES DEL BACKEND
    # =====================================

    def mostrar_pendientes(self):

        self.lista_pendientes.clear_widgets()

        pendientes = self.datos.get(
            "requisitos_pendientes",
            []
        )

        if not pendientes:
            return

        self.lista_pendientes.add_widget(
            MDLabel(
                text="Requisitos pendientes",
                bold=True,
                adaptive_height=True,
                theme_text_color="Custom",
                text_color=NARANJA
            )
        )

        for pendiente in pendientes:

            self.lista_pendientes.add_widget(
                MDLabel(
                    text=f"• {pendiente}",
                    adaptive_height=True
                )
            )

    # =====================================
    # CONFIRMACIÓN
    # =====================================

    def confirmar_publicacion(self, *args):

        if (
            self.cargando
            or self.procesando
            or not self.puede_editar()
            or not self.datos
            or self.dialogo is not None
        ):
            return

        publicado = self.datos.get(
            "publicado",
            False
        )

        if (
            not publicado
            and not self.datos.get(
                "puede_publicar",
                False
            )
        ):

            mostrar_dialogo(
                "Información",
                "Todavía existen requisitos pendientes."
            )
            return

        if publicado:

            accion = "Despublicar"

            mensaje = (
                "El establecimiento dejará de "
                "estar visible públicamente.\n\n"
                "Podrás publicarlo nuevamente "
                "cuando lo necesites."
            )

        else:

            accion = "Publicar"

            mensaje = (
                "El establecimiento estará visible "
                "para los usuarios de Turtly.\n\n"
                "Podrán consultar sus servicios "
                "y disponibilidad."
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
            on_release=self.cerrar_dialogo
        )

        confirmar.bind(
            on_release=lambda *args:
                self.ejecutar_publicacion(
                    not publicado
                )
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text=f"{accion} establecimiento"
            ),
            MDDialogSupportingText(
                text=(
                    f"{mensaje}\n\n"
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
    # PUBLICAR / DESPUBLICAR
    # =====================================

    def ejecutar_publicacion(self, publicar):

        if (
            self.procesando
            or self.cargando
            or not self.puede_editar()
        ):
            return

        self.cerrar_dialogo()

        app = MDApp.get_running_app()

        id_establecimiento = (
            self.id_establecimiento
        )

        version = self.version_carga

        funcion = (
            publicar_establecimiento
            if publicar
            else despublicar_establecimiento
        )

        self.procesando = True

        self.actualizar_controles()

        ejecutar_tarea(
            tarea=lambda: funcion(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.resultado_publicacion(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_publicacion(
                    mensaje,
                    version
                )
        )

    # =====================================
    # PROCESAR RESPUESTA
    # =====================================

    def resultado_publicacion(
        self,
        respuesta,
        version
    ):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        if (
            respuesta is not None
            and respuesta.status_code == 200
        ):

            datos = respuesta.json()

            self.sincronizar_publicacion(
                datos
            )

            mensaje = (
                "El establecimiento se publicó correctamente."
                if datos.get("publicado")
                else "El establecimiento se despublicó correctamente."
            )

            self.cargar_requisitos()

            mostrar_dialogo(
                "Operación exitosa",
                mensaje
            )

            return

        self.actualizar_controles()

        mensaje = (
            "No se pudo actualizar la publicación."
        )

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "Establecimiento no disponible.",
                409: "Existen requisitos pendientes o un conflicto.",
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

                    pendientes = detalle.get(
                        "requisitos_pendientes",
                        []
                    )

                    if pendientes:

                        mensaje += "\n\n" + "\n".join(
                            f"• {p}"
                            for p in pendientes
                        )

            except ValueError:
                pass


        # Actualizar los requisitos por si cambiaron.
        self.cargar_requisitos()

        mostrar_dialogo("Error", mensaje)

    def error_publicacion(self, mensaje, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.cargar_requisitos()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # SINCRONIZACIÓN DEL ESTABLECIMIENTO
    # =====================================

    def sincronizar_publicacion(self, datos):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        establecimiento = membresia[
            "establecimiento"
        ]

        if (
            establecimiento["id_establecimiento"]
            != self.id_establecimiento
        ):
            return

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

    # =====================================
    # ESTADO DE CONTROLES
    # =====================================

    def actualizar_controles(self):

        publicado = self.datos.get(
            "publicado",
            False
        )

        puede_publicar = self.datos.get(
            "puede_publicar",
            False
        )

        self.boton_accion.disabled = (
            self.cargando
            or self.procesando
            or not self.datos
            or not self.puede_editar()
            or (
                not publicado
                and not puede_publicar
            )
        )

        self.boton_actualizar.disabled = (
            self.cargando or self.procesando
        )

        self.boton_volver.disabled = (
            self.procesando
        )

        if self.procesando:

            self.texto_accion.text = (
                "Procesando..."
            )

        elif publicado:

            self.texto_accion.text = (
                "Despublicar establecimiento"
            )

        else:

            self.texto_accion.text = (
                "Publicar establecimiento"
            )

        self.boton_accion.md_bg_color = AZUL
