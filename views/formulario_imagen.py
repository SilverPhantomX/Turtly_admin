from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from urllib.parse import urlsplit

from kivy.metrics import dp
from kivy.uix.image import AsyncImage
from views.componentes import registrar_error_imagen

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
from kivymd.uix.selectioncontrol import MDCheckbox

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea

from services.imagen_service import (
    crear_imagen,
    editar_imagen
)


# Color principal definido en views.estilos.

GRIS = (0.5, 0.5, 0.5, 1)
GRIS_CLARO = (0.93, 0.93, 0.95, 1)


class FormularioImagenScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.modo = "crear"

        self.imagen_original = None
        self.id_establecimiento = None

        self.procesando = False
        self.version_carga = 0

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

        self.lbl_titulo = MDLabel(
            text="Nueva imagen",
            bold=True,
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        titulos.add_widget(self.lbl_titulo)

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
            spacing=dp(12)
        )

        # =====================================
        # VISTA PREVIA
        # =====================================

        contenido.add_widget(
            MDLabel(
                text="Vista previa",
                bold=True,
                size_hint_y=None,
                height=dp(28),
                theme_text_color="Custom",
                text_color=AZUL
            )
        )

        self.contenedor_imagen = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(180),
            md_bg_color=GRIS_CLARO,
            radius=[dp(12)],
            padding=dp(8)
        )

        contenido.add_widget(
            self.contenedor_imagen
        )

        self.mostrar_vista_vacia()

        self.lbl_vista_previa = MDLabel(
            text="",
            halign="center",
            size_hint_y=None,
            height=dp(36),
            theme_text_color="Secondary"
        )

        contenido.add_widget(
            self.lbl_vista_previa
        )

        # =====================================
        # URL
        # =====================================

        self.campo_url = MDTextField(
            MDTextFieldHintText(
                text="URL de la imagen *"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False,
            size_hint_y=None,
            height=dp(56)
        )

        self.campo_url.bind(
            text=self.cambio_url
        )

        contenido.add_widget(
            self.campo_url
        )

        self.boton_previsualizar = MDButton(
            MDButtonText(
                text="Cargar vista previa",
                theme_text_color="Custom",
                text_color=AZUL
            ),
            style="outlined",
            pos_hint={"center_x": 0.5}
        )

        self.boton_previsualizar.bind(
            on_release=self.previsualizar
        )

        contenido.add_widget(
            self.boton_previsualizar
        )

        # =====================================
        # DESCRIPCIÓN
        # =====================================

        self.campo_descripcion = MDTextField(
            MDTextFieldHintText(
                text="Descripción (opcional)"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=True,
            size_hint_y=None,
            height=dp(100)
        )

        contenido.add_widget(
            self.campo_descripcion
        )

        self.lbl_caracteres = MDLabel(
            text="0/255 caracteres",
            halign="right",
            size_hint_y=None,
            height=dp(24),
            theme_text_color="Secondary"
        )

        contenido.add_widget(
            self.lbl_caracteres
        )

        self.campo_descripcion.bind(
            text=self.actualizar_caracteres
        )

        # =====================================
        # ORDEN
        # =====================================

        self.campo_orden = MDTextField(
            MDTextFieldHintText(
                text="Orden de visualización"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=dp(56),
            text="0"
        )

        contenido.add_widget(
            self.campo_orden
        )

        contenido.add_widget(
            MDLabel(
                text=(
                    "Las imágenes con menor orden "
                    "se mostrarán primero, después "
                    "de la portada."
                ),
                adaptive_height=True,
                theme_text_color="Secondary"
            )
        )

        # =====================================
        # PORTADA
        # =====================================

        self.contenedor_portada = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(44)
        )

        self.check_portada = MDCheckbox(
            size_hint=(None, None),
            size=(dp(40), dp(40))
        )

        self.check_portada.bind(
            active=self.actualizar_portada
        )

        self.contenedor_portada.add_widget(
            self.check_portada
        )

        self.contenedor_portada.add_widget(
            MDLabel(
                text="Establecer como portada"
            )
        )

        contenido.add_widget(
            self.contenedor_portada
        )

        self.lbl_portada = MDLabel(
            text="",
            size_hint_y=None,
            height=0,
            opacity=0,
            theme_text_color="Secondary"
        )

        contenido.add_widget(
            self.lbl_portada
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
            text="Guardar imagen",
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

    # =====================================
    # PERMISOS
    # =====================================

    def puede_editar(self):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        return (
            membresia is not None
            and membresia["rol"] in (
                "propietario",
                "administrador"
            )
        )

    # =====================================
    # PREPARAR CREACIÓN
    # =====================================

    def preparar_creacion(self):

        self.modo = "crear"
        self.imagen_original = None

    # =====================================
    # PREPARAR EDICIÓN
    # =====================================

    def preparar_edicion(self, imagen):

        self.modo = "editar"

        self.imagen_original = dict(imagen)

    # =====================================
    # ENTRADA Y SALIDA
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

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.version_carga += 1

        self.limpiar_campos()

        if self.modo == "crear":

            self.lbl_titulo.text = "Nueva imagen"

            self.contenedor_portada.height = dp(44)
            self.contenedor_portada.opacity = 1
            self.contenedor_portada.disabled = False

        else:

            self.lbl_titulo.text = "Editar imagen"

            self.contenedor_portada.height = 0
            self.contenedor_portada.opacity = 0
            self.contenedor_portada.disabled = True

            self.cargar_imagen_original()

        self.actualizar_portada()
        self.actualizar_controles()

    def on_leave(self, *args):

        self.version_carga += 1

        self.mostrar_vista_vacia()

    def volver(self, *args):

        if self.procesando:
            return

        self.manager.current = "imagenes"

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current
            == "formulario_imagen"
        )

    # =====================================
    # CARGAR DATOS EXISTENTES
    # =====================================

    def cargar_imagen_original(self):

        imagen = self.imagen_original

        if imagen is None:
            return

        self.campo_url.text = (
            imagen["imagen_url"]
        )

        self.campo_descripcion.text = (
            imagen.get("descripcion") or ""
        )

        self.campo_orden.text = str(
            imagen["orden"]
        )

        self.check_portada.active = (
            imagen["es_portada"]
        )

        self.previsualizar()

    # =====================================
    # VISTA PREVIA VACÍA
    # =====================================

    def mostrar_vista_vacia(self):

        self.contenedor_imagen.clear_widgets()

        icono = MDIconButton(
            icon="image-outline",
            theme_font_size="Custom",
            font_size="48sp",
            theme_icon_color="Custom",
            icon_color=GRIS,
            size_hint=(None, None),
            size=(dp(64), dp(64)),
            pos_hint={"center_x": 0.5}
        )

        self.contenedor_imagen.add_widget(
            MDBoxLayout()
        )

        self.contenedor_imagen.add_widget(
            icono
        )

        self.contenedor_imagen.add_widget(
            MDLabel(
                text="Sin vista previa",
                halign="center",
                size_hint_y=None,
                height=dp(30),
                theme_text_color="Secondary"
            )
        )

        self.contenedor_imagen.add_widget(
            MDBoxLayout()
        )

    # =====================================
    # VALIDACIÓN DE URL
    # =====================================

    def validar_url(self, texto):

        url = texto.strip()

        if not url:

            raise ValueError(
                "Ingresa la URL de la imagen."
            )

        if len(url) > 2083:

            raise ValueError(
                "La URL es demasiado extensa."
            )

        if any(c.isspace() for c in url):

            raise ValueError(
                "La URL no debe contener espacios."
            )

        try:

            partes = urlsplit(url)

            if (
                partes.scheme not in ("http", "https")
                or not partes.hostname
                or partes.username is not None
                or partes.password is not None
            ):
                raise ValueError

            # Valida también el puerto, si existe.
            _ = partes.port

        except ValueError:

            raise ValueError(
                "Ingresa una URL HTTP o HTTPS válida."
            )

        return url

    # =====================================
    # CARGAR VISTA PREVIA
    # =====================================

    def previsualizar(self, *args):

        if self.procesando:
            return

        try:

            url = self.validar_url(
                self.campo_url.text
            )

        except ValueError as error:

            mostrar_dialogo(
                "Error",
                str(error)
            )
            return

        self.contenedor_imagen.clear_widgets()

        foto = AsyncImage(
            source=url,
            fit_mode="contain",
            size_hint=(1, 1)
        )

        self.contenedor_imagen.add_widget(foto)
        foto.bind(on_error=registrar_error_imagen)

        self.lbl_vista_previa.text = (
            "Vista previa solicitada."
        )

    def cambio_url(self, *args):

        self.mostrar_vista_vacia()

        self.lbl_vista_previa.text = (
            "Presiona Cargar vista previa."
            if self.campo_url.text.strip()
            else ""
        )

    # =====================================
    # DESCRIPCIÓN
    # =====================================

    def actualizar_caracteres(
        self,
        instancia,
        texto
    ):

        self.lbl_caracteres.text = (
            f"{len(texto)}/255 caracteres"
        )

    # =====================================
    # PORTADA
    # =====================================

    def actualizar_portada(self, *args):

        mensaje = ""

        if self.modo == "crear":

            if self.check_portada.active:

                mensaje = (
                    "Esta imagen reemplazará "
                    "la portada anterior."
                )

        elif self.imagen_original is not None:

            if self.imagen_original["es_portada"]:

                mensaje = (
                    "Esta imagen es la portada actual."
                )

        self.lbl_portada.text = mensaje

        self.lbl_portada.opacity = (
            1 if mensaje else 0
        )

        self.lbl_portada.height = (
            dp(44) if mensaje else 0
        )

    # =====================================
    # CONSTRUIR DATOS
    # =====================================

    def construir_datos(self):

        url = self.validar_url(
            self.campo_url.text
        )

        descripcion = (
            self.campo_descripcion.text.strip()
            or None
        )

        if descripcion and len(descripcion) > 255:

            raise ValueError(
                "La descripción admite "
                "hasta 255 caracteres."
            )

        texto_orden = (
            self.campo_orden.text.strip()
        )

        try:

            orden = int(texto_orden)

            if not 0 <= orden <= 2147483647:
                raise ValueError

        except ValueError:

            raise ValueError(
                "El orden debe ser un entero "
                "entre 0 y 2147483647."
            )

        datos = {
            "imagen_url": url,
            "descripcion": descripcion,
            "orden": orden
        }

        if self.modo == "crear":

            datos["es_portada"] = (
                self.check_portada.active
            )

        return datos

    # =====================================
    # GUARDAR
    # =====================================

    def guardar(self, *args):

        if (
            self.procesando
            or not self.puede_editar()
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

        app = MDApp.get_running_app()

        id_establecimiento = (
            self.id_establecimiento
        )

        modo = self.modo

        version = self.version_carga

        if modo == "editar":

            if (
                self.imagen_original is None
                or not self.imagen_original["activo"]
            ):

                mostrar_dialogo(
                    "Error",
                    "La imagen no está disponible."
                )
                return

            id_imagen = self.imagen_original[
                "id_imagen"
            ]

            cambios = {
                clave: valor
                for clave, valor in datos.items()
                if valor != self.imagen_original.get(
                    clave
                )
            }

            if not cambios:

                mostrar_dialogo(
                    "Información",
                    "No se realizaron cambios."
                )
                return

            def tarea():

                return editar_imagen(
                    app.sesion,
                    id_establecimiento,
                    id_imagen,
                    cambios
                )

        else:

            def tarea():

                return crear_imagen(
                    app.sesion,
                    id_establecimiento,
                    datos
                )

        self.procesando = True

        self.actualizar_controles()

        ejecutar_tarea(
            tarea=tarea,
            al_completar=lambda respuesta:
                self.resultado_guardado(
                    respuesta,
                    version,
                    modo
                ),
            al_error=lambda mensaje:
                self.error_guardado(
                    mensaje,
                    version
                )
        )

    # =====================================
    # RESULTADO
    # =====================================

    def resultado_guardado(
        self,
        respuesta,
        version,
        modo
    ):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.actualizar_controles()

        codigo_esperado = (
            201 if modo == "crear" else 200
        )

        if (
            respuesta is not None
            and respuesta.status_code == codigo_esperado
        ):

            mensaje = (
                "La imagen se agregó correctamente."
                if modo == "crear"
                else "La imagen se actualizó correctamente."
            )

            self.manager.current = "imagenes"

            mostrar_dialogo(
                "Operación exitosa",
                mensaje
            )

            return

        mensaje = "No se pudo guardar la imagen."

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "Imagen o establecimiento no disponible.",
                409: "Existe un conflicto con la imagen.",
                422: "Revisa la URL y los datos ingresados.",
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

            print("HTTP:", respuesta.status_code)
            print("Respuesta:", respuesta.text)

        mostrar_dialogo(
            "Error",
            mensaje
        )

    def error_guardado(self, mensaje, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.actualizar_controles()

        mostrar_dialogo(
            "Error",
            mensaje
        )

    # =====================================
    # CONTROLES
    # =====================================

    def actualizar_controles(self):

        bloqueado = (
            self.procesando
            or not self.puede_editar()
        )

        controles = [
            self.campo_url,
            self.campo_descripcion,
            self.campo_orden,
            self.boton_previsualizar,
            self.boton_guardar
        ]

        for control in controles:

            control.disabled = bloqueado

        self.check_portada.disabled = (
            bloqueado
            or self.modo != "crear"
        )

        self.boton_volver.disabled = (
            self.procesando
        )

        self.texto_guardar.text = (
            "Guardando..."
            if self.procesando
            else "Guardar imagen"
        )

    # =====================================
    # LIMPIAR FORMULARIO
    # =====================================

    def limpiar_campos(self):

        self.campo_url.text = ""
        self.campo_descripcion.text = ""
        self.campo_orden.text = "0"

        self.check_portada.active = False

        self.lbl_caracteres.text = (
            "0/255 caracteres"
        )

        self.lbl_vista_previa.text = ""

        self.mostrar_vista_vacia()
