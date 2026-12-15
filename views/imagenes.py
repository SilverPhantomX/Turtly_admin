from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivy.metrics import dp
from kivy.uix.image import AsyncImage
from views.componentes import registrar_error_imagen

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
from kivymd.uix.selectioncontrol import MDCheckbox

from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo

from services.lecturas_offline import mensaje_copia
from services.tareas import ejecutar_tarea
from services.imagen_service import (
    obtener_imagenes,
    establecer_portada,
    desactivar_imagen,
    reactivar_imagen
)
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)

from services.establecimiento_service import (
    obtener_establecimiento_admin
)


# Color principal definido en views.estilos.

VERDE = (0.1, 0.6, 0.3, 1)
GRIS = (0.5, 0.5, 0.5, 1)
GRIS_CLARO = (0.93, 0.93, 0.95, 1)


class ImagenesScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.imagenes = []
        self.tarjetas = {}

        self.id_establecimiento = None
        self.rol = None

        self.version_carga = 0
        self.cargando = False
        self.procesando = False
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

        fila_header = MDBoxLayout(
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
            on_release=self.volver
        )

        fila_header.add_widget(volver)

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
                text="Imágenes",
                bold=True,
                halign="center",
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        fila_header.add_widget(titulos)

        fila_header.add_widget(
            MDBoxLayout(
                size_hint_x=None,
                width=dp(40)
            )
        )

        header.add_widget(fila_header)

        self.lbl_cantidad = MDLabel(
            text="Imágenes: 0",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        header.add_widget(
            self.lbl_cantidad
        )

        layout.add_widget(header)

        # =====================================
        # FILTROS Y BOTÓN CREAR
        # =====================================

        controles = MDBoxLayout(
            size_hint_y=None,
            height=dp(60),
            padding=dp(8),
            spacing=dp(4)
        )

        self.check_inactivas = MDCheckbox(
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5}
        )

        self.check_inactivas.bind(
            active=self.filtrar_imagenes
        )

        controles.add_widget(
            self.check_inactivas
        )

        controles.add_widget(
            MDLabel(text="Inactivas")
        )

        self.boton_crear = MDButton(
            MDButtonText(
                text="+ Nueva imagen",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_y": 0.5}
        )

        self.boton_crear.bind(
            on_release=self.nueva_imagen
        )

        controles.add_widget(
            self.boton_crear
        )

        layout.add_widget(controles)

        # =====================================
        # LISTADO
        # =====================================

        self.scroll = MDScrollView(
            do_scroll_x=False,
            bar_width=dp(4)
        )

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(10),
            spacing=dp(12)
        )

        self.scroll.add_widget(self.lista)

        layout.add_widget(self.scroll)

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

        self.imagenes = []
        self.tarjetas.clear()

        self.cargar_imagenes()

    def on_leave(self, *args):

        self.version_carga += 1
        self.cerrar_dialogo()

    def volver(self, *args):

        if self.procesando:
            return

        self.manager.current = "gestion"

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "imagenes"
        )

    # =====================================
    # CARGAR IMÁGENES
    # =====================================

    def cargar_imagenes(self):

        app = MDApp.get_running_app()

        self.version_carga += 1
        version = self.version_carga

        id_establecimiento = (
            self.id_establecimiento
        )

        self.cargando = True

        self.boton_crear.disabled = True

        self.mostrar_mensaje(
            "Cargando imágenes..."
        )

        ejecutar_tarea(
            tarea=lambda: obtener_imagenes(
                app.sesion,
                id_establecimiento,
                incluir_inactivas=True
            ),
            al_completar=lambda respuesta:
                self.resultado_imagenes(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_imagenes(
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
                mensaje_copia(respuesta, "No se pudieron cargar las imágenes."),
                version
            )
            return

        self.imagenes = respuesta.json()

        self.tarjetas.clear()

        self.cargando = False

        self.boton_crear.disabled = (
            not self.puede_editar()
            or self.procesando
        )

        self.filtrar_imagenes()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.imagenes = []

        self.tarjetas.clear()

        self.boton_crear.disabled = (
            not self.puede_editar()
            or self.procesando
        )

        self.mostrar_mensaje(mensaje)

        reintentar = MDButton(
            MDButtonText(text="Reintentar"),
            style="outlined",
            pos_hint={"center_x": 0.5}
        )

        reintentar.bind(
            on_release=lambda *args:
                self.cargar_imagenes()
        )

        self.lista.add_widget(reintentar)

    def mostrar_mensaje(self, mensaje):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = "Imágenes: 0"

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                size_hint_y=None,
                height=dp(60)
            )
        )

    # =====================================
    # FILTROS
    # =====================================

    def filtrar_imagenes(self, *args):

        if self.cargando:
            return

        filtradas = [
            imagen
            for imagen in self.imagenes
            if (
                imagen["activo"]
                or self.check_inactivas.active
            )
        ]

        filtradas.sort(
            key=lambda imagen: (
                not imagen["activo"],
                not imagen["es_portada"],
                imagen["orden"],
                imagen["id_imagen"]
            )
        )

        self.mostrar_imagenes(filtradas)

    # =====================================
    # MOSTRAR LISTADO
    # =====================================

    def mostrar_imagenes(self, imagenes):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = (
            f"Imágenes: {len(imagenes)} "
            f"de {len(self.imagenes)}"
        )

        if not imagenes:

            self.mostrar_lista_vacia()
            return

        for imagen in imagenes:

            identificador = imagen["id_imagen"]

            if identificador not in self.tarjetas:

                self.tarjetas[identificador] = (
                    self.crear_tarjeta(imagen)
                )

            self.lista.add_widget(
                self.tarjetas[identificador]
            )

    def mostrar_lista_vacia(self):

        contenedor = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(220),
            padding=dp(15),
            spacing=dp(10)
        )

        contenedor.add_widget(
            MDIconButton(
                icon="image-multiple-outline",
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
                text=(
                    "Todavía no hay imágenes"
                    if not self.imagenes
                    else "No hay imágenes activas"
                ),
                halign="center",
                bold=True
            )
        )

        mensaje = (
            "Agrega fotografías para mostrar "
            "tu establecimiento a los usuarios."
            if self.puede_editar()
            else "No hay fotografías disponibles."
        )

        contenedor.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                theme_text_color="Secondary"
            )
        )

        self.lista.add_widget(contenedor)

    # =====================================
    # TARJETAS
    # =====================================

    def crear_tarjeta(self, imagen):

        puede_editar = self.puede_editar()

        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(
                315 if puede_editar else 260
            ),
            radius=[dp(12)],
            padding=dp(10),
            spacing=dp(6)
        )

        # Vista previa

        contenedor_imagen = MDBoxLayout(
            size_hint_y=None,
            height=dp(160),
            md_bg_color=GRIS_CLARO,
            radius=[dp(8)]
        )

        foto = AsyncImage(
            source=imagen.get("imagen_url", ""),
            fit_mode="contain",
            size_hint=(1, 1),
            opacity=(
                1 if imagen["activo"] else 0.5
            )
        )

        contenedor_imagen.add_widget(foto)
        foto.bind(on_error=registrar_error_imagen)

        tarjeta.add_widget(
            contenedor_imagen
        )

        # Descripción

        descripcion = (
            imagen.get("descripcion")
            or "Sin descripción"
        )

        if len(descripcion) > 80:

            descripcion = (
                descripcion[:77] + "..."
            )

        tarjeta.add_widget(
            MDLabel(
                text=descripcion,
                bold=True,
                size_hint_y=None,
                height=dp(40)
            )
        )

        # Estado y portada

        fila_estado = MDBoxLayout(
            size_hint_y=None,
            height=dp(26)
        )

        fila_estado.add_widget(
            MDLabel(
                text=(
                    "Activa"
                    if imagen["activo"]
                    else "Inactiva"
                ),
                theme_text_color="Custom",
                text_color=(
                    VERDE
                    if imagen["activo"]
                    else GRIS
                )
            )
        )

        if imagen["es_portada"]:

            fila_estado.add_widget(
                MDLabel(
                    text="★ Portada",
                    halign="right",
                    bold=True,
                    theme_text_color="Custom",
                    text_color=AZUL
                )
            )

        tarjeta.add_widget(fila_estado)

        # Orden

        tarjeta.add_widget(
            MDLabel(
                text=f"Orden: {imagen['orden']}",
                size_hint_y=None,
                height=dp(22),
                theme_text_color="Secondary"
            )
        )

        # Acciones

        if puede_editar:

            tarjeta.add_widget(
                self.crear_acciones(imagen)
            )

        return tarjeta

    # =====================================
    # BOTONES DE ACCIONES
    # =====================================

    def crear_acciones(self, imagen):

        fila = MDBoxLayout(
            size_hint_y=None,
            height=dp(44),
            spacing=dp(2)
        )

        if imagen["activo"]:

            editar = MDIconButton(
                icon="pencil-outline",
                theme_icon_color="Custom",
                icon_color=AZUL
            )

            editar.bind(
                on_release=lambda *args:
                    self.editar_imagen(imagen)
            )

            fila.add_widget(editar)

            portada = MDIconButton(
                icon=(
                    "star"
                    if imagen["es_portada"]
                    else "star-outline"
                ),
                theme_icon_color="Custom",
                icon_color=AZUL,
                disabled=imagen["es_portada"]
            )

            portada.bind(
                on_release=lambda *args:
                    self.cambiar_portada(imagen)
            )

            fila.add_widget(portada)

        fila.add_widget(MDBoxLayout())

        estado = MDButton(
            MDButtonText(
                text=(
                    "Desactivar"
                    if imagen["activo"]
                    else "Reactivar"
                )
            ),
            style="text"
        )

        estado.bind(
            on_release=lambda *args:
                self.cambiar_estado(imagen)
        )

        fila.add_widget(estado)

        return fila

    # =====================================
    # OPERACIONES PROVISIONALES
    # =====================================

    def nueva_imagen(self, *args):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando
        ):
            return

        formulario = self.manager.get_screen(
            "formulario_imagen"
        )

        formulario.preparar_creacion()

        self.manager.current = "formulario_imagen"


    def editar_imagen(self, imagen):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando
            or not imagen["activo"]
        ):
            return

        formulario = self.manager.get_screen(
            "formulario_imagen"
        )

        formulario.preparar_edicion(imagen)

        self.manager.current = "formulario_imagen"

    def cambiar_portada(self, imagen):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando
            or not imagen["activo"]
            or imagen["es_portada"]
        ):
            return
    
        descripcion = (
            imagen.get("descripcion")
            or "Imagen sin descripción"
        )
    
        self.confirmar_operacion(
            titulo="Cambiar portada",
            mensaje=(
                f"{descripcion}\n\n"
                "Esta imagen reemplazará "
                "la portada actual del establecimiento.\n\n"
                "¿Deseas continuar?"
            ),
            texto_boton="Establecer portada",
            imagen=imagen,
            operacion="portada"
        )

    def cambiar_estado(self, imagen):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando
        ):
            return

        descripcion = (
            imagen.get("descripcion")
            or "Imagen sin descripción"
        )

        if imagen["activo"]:

            accion = "Desactivar"
            operacion = "desactivar"

            mensaje = (
                "La imagen dejará de estar visible "
                "para los usuarios."
            )

            if imagen["es_portada"]:

                mensaje += (
                    "\n\nTambién dejará de ser "
                    "la portada del establecimiento."
                )

        else:

            accion = "Reactivar"
            operacion = "reactivar"

            mensaje = (
                "La imagen volverá a estar disponible "
                "en la galería del establecimiento."
            )

        self.confirmar_operacion(
            titulo=f"{accion} imagen",
            mensaje=(
                f"{descripcion}\n\n"
                f"{mensaje}\n\n"
                "¿Deseas continuar?"
            ),
            texto_boton=accion,
            imagen=imagen,
            operacion=operacion
        )
        
    def confirmar_operacion(
        self,
        titulo,
        mensaje,
        texto_boton,
        imagen,
        operacion
    ):

        if self.dialogo is not None:
            return

        cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        confirmar = MDButton(
            MDButtonText(text=texto_boton),
            style="text"
        )

        cancelar.bind(
            on_release=self.cerrar_dialogo
        )

        confirmar.bind(
            on_release=lambda *args:
                self.ejecutar_operacion(
                    imagen,
                    operacion
                )
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text=titulo
            ),
            MDDialogSupportingText(
                text=mensaje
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
            
    def ejecutar_operacion(self, imagen, operacion):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando
        ):
            return

        self.cerrar_dialogo()

        operaciones = {
            "portada": establecer_portada,
            "desactivar": desactivar_imagen,
            "reactivar": reactivar_imagen
        }

        funcion = operaciones.get(operacion)

        if funcion is None:
            return

        app = MDApp.get_running_app()

        id_establecimiento = self.id_establecimiento
        id_imagen = imagen["id_imagen"]
        version = self.version_carga

        self.procesando = True
        self.boton_crear.disabled = True

        ejecutar_tarea(
            tarea=lambda: funcion(
                app.sesion,
                id_establecimiento,
                id_imagen
            ),
            al_completar=lambda respuesta:
                self.resultado_operacion(
                    respuesta,
                    operacion,
                    version
                ),
            al_error=lambda mensaje:
                self.error_operacion(
                    mensaje,
                    version
                )
        )


    def resultado_operacion(
        self,
        respuesta,
        operacion,
        version
    ):

        if not self.carga_vigente(version):

            self.procesando = False
            return

        if (
            respuesta is not None
            and respuesta.status_code in (200, 204)
        ):

            self.actualizar_establecimiento(
                operacion,
                version
            )

            return

        self.procesando = False

        self.boton_crear.disabled = (
            not self.puede_editar()
        )

        mensaje = "No se pudo actualizar la imagen."

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "No se encontró la imagen.",
                409: "Existe un conflicto con la imagen.",
                422: "La operación no es válida.",
                429: "Demasiadas solicitudes."
            }

            mensaje = mensajes.get(
                respuesta.status_code,
                mensaje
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

            except ValueError:
                pass


        mostrar_dialogo("Error", mensaje)


    def error_operacion(self, mensaje, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.boton_crear.disabled = (
            not self.puede_editar()
        )

        mostrar_dialogo("Error", mensaje)
        
    def actualizar_establecimiento(
        self,
        operacion,
        version
    ):

        app = MDApp.get_running_app()

        id_establecimiento = self.id_establecimiento

        ejecutar_tarea(
            tarea=lambda: obtener_establecimiento_admin(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.finalizar_operacion(
                    respuesta,
                    operacion,
                    version
                ),
            al_error=lambda mensaje:
                self.finalizar_operacion(
                    None,
                    operacion,
                    version
                )
        )


    def finalizar_operacion(
        self,
        respuesta,
        operacion,
        version
    ):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        mensajes = {
            "portada": "La portada se actualizó correctamente.",
            "desactivar": "La imagen se desactivó correctamente.",
            "reactivar": "La imagen se reactivó correctamente."
        }

        mensaje = mensajes.get(
            operacion,
            "Operación realizada correctamente."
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

                establecimiento = membresia["establecimiento"]

                for clave in (
                    "nombre",
                    "ciudad",
                    "activo",
                    "publicado",
                    "logo_url"
                ):

                    if clave in datos:

                        establecimiento[clave] = datos[clave]

        else:

            mensaje += (
                "\n\nNo se pudo sincronizar "
                "la información del establecimiento."
            )

        self.cargar_imagenes()

        mostrar_dialogo(
            "Operación exitosa",
            mensaje
        )
