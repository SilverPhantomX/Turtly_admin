from views.componentes import logo
from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from views.header import CampanaNotificaciones
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel, MDIcon
from kivymd.uix.card import MDCard

from kivymd.uix.button import (
    MDButton,
    MDButtonText,
    MDButtonIcon,
    MDIconButton
)

from kivy.metrics import dp

from services.tareas import ejecutar_tarea
from services.imagen_service import obtener_imagenes
from services.portadas_offline import portada_guardada
from views.portada import Portada, url_portada
from services.establecimiento_service import (
    obtener_mis_establecimientos
)


# Color principal definido en views.estilos.

GRIS = (0.45, 0.48, 0.52, 1)
VERDE = (0.1, 0.6, 0.3, 1)

FONDO_TARJETA = BLANCO
FONDO_ICONO = AZUL_SUAVE


class MisEstablecimientosScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.procesando = False
        self.cerrando = False
        self.version_carga = 0
        self.membresias = []

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # =====================================
        # ENCABEZADO
        # =====================================

        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(80),
            padding=[dp(8), dp(8)],
            md_bg_color=AZUL
        )

        header.add_widget(logo(40, LOGO_BLANCO))

        titulos = MDBoxLayout(
            orientation="vertical"
        )

        titulos.add_widget(
            MDLabel(
                text="Turtly Admin",
                halign="center",
                bold=True,
                theme_font_size="Custom",
                font_size="23sp",
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        titulos.add_widget(
            MDLabel(
                text="Panel de administración",
                halign="center",
                theme_font_size="Custom",
                font_size="12sp",
                theme_text_color="Custom",
                text_color=(0.83, 0.91, 0.97, 1)
            )
        )

        header.add_widget(titulos)
        header.add_widget(CampanaNotificaciones())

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
        self.boton_cerrar = MDIconButton(
            icon="logout", theme_icon_color="Custom", icon_color=BLANCO,
            size_hint=(None, None), size=(dp(48), dp(48)),
            pos_hint={"center_y": 0.5}, on_release=self.cerrar_sesion,
        )
        header.add_widget(self.boton_cerrar)

        layout.add_widget(header)

        # =====================================
        # PRESENTACIÓN
        # =====================================

        presentacion = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(110),
            padding=[dp(15), dp(10)],
            spacing=dp(6)
        )

        presentacion.add_widget(
            MDLabel(
                text="Mis establecimientos",
                bold=True,
                theme_font_size="Custom",
                font_size="21sp",
                theme_text_color="Custom",
                text_color=AZUL,
                size_hint_y=None,
                height=dp(30)
            )
        )

        presentacion.add_widget(
            MDLabel(
                text=(
                    "Selecciona el establecimiento "
                    "que deseas administrar."
                ),
                theme_text_color="Custom",
                text_color=GRIS
            )
        )

        fila_contador = MDBoxLayout(
            size_hint_y=None,
            height=dp(24)
        )

        fila_contador.add_widget(
            MDLabel(
                text="Establecimientos activos",
                theme_font_size="Custom",
                font_size="13sp",
                theme_text_color="Custom",
                text_color=GRIS
            )
        )

        self.lbl_cantidad = MDLabel(
            text="0",
            halign="right",
            bold=True,
            theme_text_color="Custom",
            text_color=AZUL,
            size_hint_x=None,
            width=dp(45)
        )

        fila_contador.add_widget(
            self.lbl_cantidad
        )

        presentacion.add_widget(fila_contador)

        layout.add_widget(presentacion)

        # =====================================
        # LISTADO DESPLAZABLE
        # =====================================

        self.scroll = MDScrollView(
            do_scroll_x=False,
            bar_width=dp(4)
        )

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=[dp(15), dp(6), dp(15), dp(12)],
            spacing=dp(12)
        )

        self.scroll.add_widget(self.lista)

        layout.add_widget(self.scroll)

        # =====================================
        # SECCIÓN INFERIOR FIJA
        # =====================================

        footer = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(116),
            padding=[dp(15), dp(10)],
            spacing=dp(8),
            md_bg_color=BLANCO
        )

        # Botón crear establecimiento

        self.boton_crear = MDButton(
            MDButtonIcon(
                icon="plus",
                theme_icon_color="Custom",
                icon_color=BLANCO
            ),
            MDButtonText(
                text="Crear establecimiento",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            theme_width="Custom",
            theme_height="Custom",
            size_hint=(1, None),
            height=dp(44)
        )

        self.boton_crear.bind(
            on_release=self.abrir_crear_establecimiento
        )

        footer.add_widget(self.boton_crear)

        # Botón establecimientos inactivos

        self.boton_inactivos = MDButton(
            MDButtonIcon(
                icon="archive-outline",
                theme_icon_color="Custom",
                icon_color=AZUL
            ),
            MDButtonText(
                text="Establecimientos inactivos",
                theme_text_color="Custom",
                text_color=AZUL
            ),
            style="outlined",
            theme_line_color="Custom",
            line_color=AZUL,
            theme_width="Custom",
            theme_height="Custom",
            size_hint=(1, None),
            height=dp(44)
        )

        self.boton_inactivos.bind(
            on_release=self.abrir_inactivos
        )

        footer.add_widget(
            self.boton_inactivos
        )

        layout.add_widget(footer)

        self.add_widget(layout)

    # =====================================
    # ENTRADA Y SALIDA
    # =====================================

    def on_pre_enter(self, *args):

        self.procesando = False

        self.cargar_establecimientos()

    def on_leave(self, *args):

        self.version_carga += 1

        self.procesando = False

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and not self.cerrando
            and self.manager.current
            == "mis_establecimientos"
        )

    def cerrar_sesion(self, *args):
        if self.cerrando:
            return

        def iniciar():
            self.cerrando = self.boton_cerrar.disabled = True
            self.version_carga += 1
            self.actualizar_controles()

        def terminar(exito):
            recargar = self.procesando and not exito
            self.cerrando = self.boton_cerrar.disabled = False
            self.procesando = False
            if exito:
                self.membresias = []
                self.lista.clear_widgets()
            elif recargar:
                self.cargar_establecimientos()
            self.actualizar_controles()

        MDApp.get_running_app().confirmar_cierre(iniciar, terminar)

    # =====================================
    # ACTUALIZAR
    # =====================================

    def actualizar(self, *args):

        if self.procesando or self.cerrando:
            return

        self.cargar_establecimientos()

    # =====================================
    # CONSULTAR ESTABLECIMIENTOS
    # =====================================

    def cargar_establecimientos(self):

        if self.procesando or self.cerrando:
            return

        self.version_carga += 1

        version = self.version_carga

        self.procesando = True

        self.membresias = []

        self.lbl_cantidad.text = "—"

        self.lista.clear_widgets()

        self.mostrar_mensaje(
            "Cargando establecimientos..."
        )

        self.actualizar_controles()

        app = MDApp.get_running_app()

        ejecutar_tarea(
            tarea=lambda: obtener_mis_establecimientos(
                app.sesion
            ),
            al_completar=lambda respuesta:
                self.resultado_establecimientos(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_establecimientos(
                    mensaje,
                    version
                )
        )

    # =====================================
    # RESULTADO DE LA CONSULTA
    # =====================================

    def resultado_establecimientos(
        self,
        respuesta,
        version
    ):

        if not self.carga_vigente(version):
            return

        self.procesando = False

        self.lista.clear_widgets()

        self.actualizar_controles()

        if respuesta is None:

            self.mostrar_error(
                "No existe una sesión activa."
            )

            return

        if respuesta.status_code != 200:

            self.mostrar_error(
                "No hay establecimientos guardados." if respuesta.headers.get("X-Turtly-Cache")
                else "No se pudieron obtener los establecimientos."
            )

            return

        membresias = respuesta.json()

        self.membresias = sorted(
            membresias,
            key=lambda m: m["establecimiento"][
                "nombre"
            ].casefold()
        )

        self.lbl_cantidad.text = str(
            len(self.membresias)
        )

        if not self.membresias:

            self.mostrar_lista_vacia()

            return

        for membresia in self.membresias:

            self.crear_tarjeta(membresia)

        self.scroll.scroll_y = 1

    # =====================================
    # TARJETAS DE ESTABLECIMIENTOS
    # =====================================

    def crear_tarjeta(self, membresia):

        establecimiento = membresia[
            "establecimiento"
        ]

        tarjeta = MDCard(
            orientation="vertical",
            size_hint_y=None,
            height=dp(176),
            padding=dp(12),
            spacing=dp(8),
            radius=[dp(14)],
            theme_bg_color="Custom",
            md_bg_color=FONDO_TARJETA,
            theme_line_color="Custom",
            line_color=BORDE
        )

        # =====================================
        # INFORMACIÓN PRINCIPAL
        # =====================================

        fila_principal = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            spacing=dp(12)
        )

        sesion = MDApp.get_running_app().sesion
        id_establecimiento = establecimiento["id_establecimiento"]

        def consultar_url():
            respuesta = obtener_imagenes(sesion, id_establecimiento)
            return url_portada(respuesta.json()) if respuesta is not None and respuesta.ok else None

        contenedor_icono = Portada(
            size_hint=(None, None),
            size=(dp(56), dp(56)),
            tamano_icono=30, consultar=lambda: portada_guardada(sesion, id_establecimiento, consultar_url),
            pos_hint={"center_y": 0.5}
        )

        fila_principal.add_widget(
            contenedor_icono
        )

        textos = MDBoxLayout(
            orientation="vertical",
            spacing=dp(2)
        )

        nombre = establecimiento["nombre"]

        textos.add_widget(
            MDLabel(
                text=nombre,
                bold=True,
                theme_font_size="Custom",
                font_size="17sp",
                shorten=True,
                shorten_from="right"
            )
        )

        ciudad = (
            establecimiento.get("ciudad")
            or "Ubicación no registrada"
        )

        fila_ciudad = MDBoxLayout(
            spacing=dp(4)
        )

        fila_ciudad.add_widget(
            MDIcon(
                icon="map-marker-outline",
                theme_font_size="Custom",
                font_size="15sp",
                theme_icon_color="Custom",
                icon_color=GRIS,
                size_hint_x=None,
                width=dp(18)
            )
        )

        fila_ciudad.add_widget(
            MDLabel(
                text=ciudad,
                theme_font_size="Custom",
                font_size="13sp",
                theme_text_color="Custom",
                text_color=GRIS,
                shorten=True,
                shorten_from="right"
            )
        )

        textos.add_widget(fila_ciudad)

        rol = membresia["rol"].capitalize()

        textos.add_widget(
            MDLabel(
                text=f"Rol: {rol}",
                theme_font_size="Custom",
                font_size="12sp",
                theme_text_color="Custom",
                text_color=GRIS
            )
        )

        fila_principal.add_widget(textos)

        tarjeta.add_widget(fila_principal)

        # =====================================
        # ESTADO DE PUBLICACIÓN
        # =====================================

        publicado = establecimiento["publicado"]

        color_estado = (
            VERDE if publicado else GRIS
        )

        fila_estado = MDBoxLayout(
            size_hint_y=None,
            height=dp(22),
            spacing=dp(6)
        )

        fila_estado.add_widget(
            MDIcon(
                icon=(
                    "check-circle-outline"
                    if publicado
                    else "eye-off-outline"
                ),
                theme_font_size="Custom",
                font_size="18sp",
                theme_icon_color="Custom",
                icon_color=color_estado,
                size_hint_x=None,
                width=dp(22)
            )
        )

        fila_estado.add_widget(
            MDLabel(
                text=(
                    "Publicado"
                    if publicado
                    else "No publicado"
                ),
                theme_font_size="Custom",
                font_size="13sp",
                theme_text_color="Custom",
                text_color=color_estado
            )
        )

        tarjeta.add_widget(fila_estado)

        # =====================================
        # BOTÓN ADMINISTRAR
        # =====================================

        boton = MDButton(
            MDButtonText(
                text="Administrar establecimiento",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            theme_width="Custom",
            theme_height="Custom",
            size_hint=(1, None),
            height=dp(48)
        )

        boton.bind(
            on_release=lambda *args, m=membresia:
                self.seleccionar_establecimiento(m)
        )

        tarjeta.add_widget(boton)

        self.lista.add_widget(tarjeta)

    # =====================================
    # LISTADO VACÍO
    # =====================================

    def mostrar_lista_vacia(self):

        contenedor = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(230),
            padding=dp(15),
            spacing=dp(12)
        )

        contenedor.add_widget(
            MDIcon(
                icon="store-outline",
                theme_font_size="Custom",
                font_size="56sp",
                theme_icon_color="Custom",
                icon_color=GRIS,
                halign="center",
                size_hint_y=None,
                height=dp(70)
            )
        )

        contenedor.add_widget(
            MDLabel(
                text="No tienes establecimientos activos",
                halign="center",
                bold=True,
                theme_text_color="Custom",
                text_color=AZUL
            )
        )

        contenedor.add_widget(
            MDLabel(
                text=(
                    "Crea un establecimiento para comenzar "
                    "o recupera uno que hayas desactivado."
                ),
                halign="center",
                theme_text_color="Custom",
                text_color=GRIS
            )
        )

        self.lista.add_widget(contenedor)

    # =====================================
    # SELECCIONAR ESTABLECIMIENTO
    # =====================================

    def seleccionar_establecimiento(
        self,
        membresia
    ):

        if self.procesando or self.cerrando:
            return

        app = MDApp.get_running_app()

        app.establecimiento_actual = membresia
        if hasattr(app.sesion, "recordar_establecimiento"):
            guardar = app.sesion.recordar_establecimiento
            identificador = membresia["establecimiento"]["id_establecimiento"]
            cuenta = app.sesion.identidad
            ejecutar_tarea(lambda: guardar(identificador, cuenta), lambda _: None, lambda _: None)

        self.manager.current = "inicio"

    # =====================================
    # MENSAJES Y ERRORES
    # =====================================

    def mostrar_mensaje(self, mensaje):

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                adaptive_height=True,
                theme_text_color="Custom",
                text_color=GRIS
            )
        )

    def mostrar_error(self, mensaje):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = "—"

        self.mostrar_mensaje(mensaje)

        reintentar = MDButton(
            MDButtonText(
                text="Reintentar",
                theme_text_color="Custom",
                text_color=AZUL
            ),
            style="outlined",
            pos_hint={"center_x": 0.5}
        )

        reintentar.bind(
            on_release=self.actualizar
        )

        self.lista.add_widget(reintentar)

    def error_establecimientos(
        self,
        mensaje,
        version
    ):

        if not self.carga_vigente(version):
            return

        self.procesando = False

        self.actualizar_controles()

        self.mostrar_error(mensaje)

    # =====================================
    # ESTADO DE CONTROLES
    # =====================================

    def actualizar_controles(self):
        bloqueado = self.procesando or self.cerrando
        offline = getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)()
        self.boton_actualizar.disabled = bloqueado
        self.boton_crear.disabled = self.boton_inactivos.disabled = bloqueado or offline

    # =====================================
    # NAVEGACIÓN
    # =====================================

    def abrir_crear_establecimiento(self, *args):

        if self.procesando or self.cerrando:
            return

        self.manager.current = (
            "crear_establecimiento"
        )

    def abrir_inactivos(self, *args):

        if self.procesando or self.cerrando:
            return

        self.manager.current = (
            "establecimientos_inactivos"
        )
