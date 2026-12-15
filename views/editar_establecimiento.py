from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from decimal import Decimal, InvalidOperation
import re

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
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)

from services.lecturas_offline import mensaje_copia
from services.establecimiento_service import (
    desactivar_establecimiento
)

from kivy.metrics import dp

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea

from services.establecimiento_service import (
    obtener_establecimiento_admin,
    editar_establecimiento
)


# Color principal definido en views.estilos.

ROJO = (0.78, 0.15, 0.15, 1)


class EditarEstablecimientoScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.datos_originales = {}
        self.categorias = []
        self.id_categoria = None
        self.id_establecimiento = None

        self.campos = {}

        self.cargando = False
        self.procesando = False
        self.version_carga = 0

        self.menu = None
        self.dialogo_desactivacion = None
        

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
                text="Información general",
                halign="center",
                bold=True,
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
            spacing=dp(14)
        )

        self.lbl_estado = MDLabel(
            text="",
            halign="center",
            size_hint_y=None,
            height=dp(30)
        )

        contenido.add_widget(
            self.lbl_estado
        )

        contenido.add_widget(
            self.crear_titulo(
                "Datos del establecimiento"
            )
        )

        contenido.add_widget(
            self.crear_campo(
                "nombre",
                "Nombre *"
            )
        )

        # =====================================
        # CATEGORÍA
        # =====================================

        contenido.add_widget(
            self.crear_titulo("Categoría")
        )

        self.texto_categoria = MDButtonText(
            text="Seleccionar categoría"
        )

        self.boton_categoria = MDButton(
            self.texto_categoria,
            style="outlined"
        )

        self.boton_categoria.bind(
            on_release=self.abrir_categorias
        )

        contenido.add_widget(
            self.boton_categoria
        )

        contenido.add_widget(
            self.crear_campo(
                "descripcion",
                "Descripción",
                multiline=True,
                altura=100
            )
        )

        # =====================================
        # UBICACIÓN
        # =====================================

        contenido.add_widget(
            self.crear_titulo("Ubicación")
        )

        campos_ubicacion = [
            ("direccion", "Dirección"),
            ("ciudad", "Ciudad"),
            ("region", "Región"),
            ("pais", "País")
        ]

        for clave, titulo in campos_ubicacion:

            contenido.add_widget(
                self.crear_campo(
                    clave,
                    titulo
                )
            )

        fila_coordenadas = MDBoxLayout(
            size_hint_y=None,
            height=dp(64),
            spacing=dp(10)
        )

        fila_coordenadas.add_widget(
            self.crear_campo(
                "latitud",
                "Latitud"
            )
        )

        fila_coordenadas.add_widget(
            self.crear_campo(
                "longitud",
                "Longitud"
            )
        )

        contenido.add_widget(
            fila_coordenadas
        )

        contenido.add_widget(
            MDLabel(
                text=(
                    "Las coordenadas son opcionales "
                    "y permiten ubicar el establecimiento."
                ),
                adaptive_height=True,
                theme_text_color="Secondary"
            )
        )

        # =====================================
        # CONTACTO
        # =====================================

        contenido.add_widget(
            self.crear_titulo("Contacto")
        )

        contenido.add_widget(
            self.crear_campo(
                "telefono",
                "Teléfono"
            )
        )

        contenido.add_widget(
            self.crear_campo(
                "correo",
                "Correo electrónico"
            )
        )

        # =====================================
        # ZONA HORARIA
        # =====================================

        contenido.add_widget(
            self.crear_titulo("Zona horaria")
        )

        self.lbl_zona_horaria = MDLabel(
            text="",
            adaptive_height=True
        )

        contenido.add_widget(
            self.lbl_zona_horaria
        )

        contenido.add_widget(
            MDLabel(
                text="Este campo no se puede modificar desde aquí.",
                adaptive_height=True,
                theme_text_color="Secondary"
            )
        )

        scroll.add_widget(contenido)
        # =====================================
        # DESACTIVACIÓN DEL ESTABLECIMIENTO
        # =====================================

        self.seccion_desactivacion = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(10)
        )

        self.seccion_desactivacion.add_widget(
            MDLabel(
                text="Administración del establecimiento",
                bold=True,
                adaptive_height=True,
                theme_text_color="Custom",
                text_color=ROJO
            )
        )

        self.seccion_desactivacion.add_widget(
            MDLabel(
                text=(
                    "Desactivar el establecimiento impedirá "
                    "su funcionamiento y lo retirará de Turtly. "
                    "Podrás reactivarlo posteriormente."
                ),
                adaptive_height=True,
                theme_text_color="Secondary"
            )
        )

        self.boton_desactivar = MDButton(
            MDButtonText(
                text="Desactivar establecimiento",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=ROJO,
            pos_hint={"center_x": 0.5}
        )

        self.boton_desactivar.bind(
            on_release=self.confirmar_desactivacion
        )

        self.seccion_desactivacion.add_widget(
            self.boton_desactivar
        )

        contenido.add_widget(
            self.seccion_desactivacion
        )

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
            text="Guardar cambios",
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

    def crear_titulo(self, texto):

        return MDLabel(
            text=texto,
            bold=True,
            size_hint_y=None,
            height=dp(28),
            theme_text_color="Custom",
            text_color=AZUL
        )

    def crear_campo(
        self,
        clave,
        titulo,
        multiline=False,
        altura=56
    ):

        campo = MDTextField(
            MDTextFieldHintText(
                text=titulo
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=multiline,
            size_hint_y=None,
            height=dp(altura)
        )

        self.campos[clave] = campo

        return campo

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

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.limpiar()

        self.cargar_datos()

    def on_leave(self, *args):

        self.version_carga += 1

        if self.menu is not None:

            self.menu.dismiss()
            self.menu = None
            
        self.cerrar_desactivacion()

    def volver(self, *args):

        if self.procesando:
            return

        self.manager.current = "gestion"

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

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current
            == "editar_establecimiento"
        )

    # =====================================
    # CARGAR INFORMACIÓN
    # =====================================

    def cargar_datos(self):

        app = MDApp.get_running_app()

        self.version_carga += 1
        version = self.version_carga

        id_establecimiento = (
            self.id_establecimiento
        )

        self.cargando = True

        self.lbl_estado.text = (
            "Cargando información..."
        )

        self.actualizar_controles()

        def tarea():

            establecimiento = (
                obtener_establecimiento_admin(
                    app.sesion,
                    id_establecimiento
                )
            )

            categorias = app.sesion.get(
                "/categorias"
            )

            return establecimiento, categorias

        ejecutar_tarea(
            tarea=tarea,
            al_completar=lambda respuestas:
                self.resultado_datos(
                    respuestas,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_datos(self, respuestas, version):

        if not self.carga_vigente(version):
            return

        establecimiento, categorias = respuestas

        if (
            establecimiento is None
            or categorias is None
            or establecimiento.status_code != 200
            or categorias.status_code != 200
        ):

            self.error_carga(
                mensaje_copia(establecimiento if establecimiento is not None and not establecimiento.ok else categorias, "No se pudo cargar la información."),
                version
            )
            return

        self.datos_originales = (
            establecimiento.json()
        )

        self.categorias = sorted(
            categorias.json(),
            key=lambda c: c["nombre"].casefold()
        )

        self.id_categoria = self.datos_originales[
            "id_categoria"
        ]

        for clave, campo in self.campos.items():

            valor = self.datos_originales.get(
                clave
            )

            campo.text = (
                str(valor)
                if valor is not None
                else ""
            )

        categoria = self.datos_originales.get(
            "categoria"
        )

        self.texto_categoria.text = (
            categoria["nombre"]
            if categoria
            else "Seleccionar categoría"
        )

        self.lbl_zona_horaria.text = (
            self.datos_originales.get(
                "zona_horaria",
                "No configurada"
            )
        )

        self.lbl_establecimiento.text = (
            self.datos_originales["nombre"]
        )

        self.actualizar_estado_publicacion()

        self.cargando = False

        self.actualizar_controles()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False
        self.datos_originales = {}

        self.lbl_estado.text = mensaje

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)

    def actualizar_estado_publicacion(self):

        if not self.datos_originales.get(
            "activo"
        ):

            estado = "Inactivo"

        elif self.datos_originales.get(
            "publicado"
        ):

            estado = "Activo · Publicado"

        else:

            estado = "Activo · No publicado"

        self.lbl_estado.text = estado

    # =====================================
    # SELECTOR DE CATEGORÍAS
    # =====================================

    def abrir_categorias(self, *args):

        if (
            self.cargando
            or self.procesando
            or not self.puede_editar()
        ):
            return

        if not self.categorias:

            mostrar_dialogo(
                "Información",
                "No hay categorías disponibles."
            )
            return

        items = []

        for categoria in self.categorias:

            items.append({
                "text": categoria["nombre"],
                "on_release": lambda c=categoria:
                    self.seleccionar_categoria(c)
            })

        self.menu = MDDropdownMenu(
            caller=self.boton_categoria,
            items=items,
            width_mult=4
        )

        self.menu.open()

    def seleccionar_categoria(self, categoria):

        if self.menu is not None:

            self.menu.dismiss()
            self.menu = None

        self.id_categoria = categoria[
            "id_categoria"
        ]

        self.texto_categoria.text = (
            categoria["nombre"]
        )

    # =====================================
    # VALIDACIONES
    # =====================================

    def validar_coordenada(
        self,
        clave,
        minimo,
        maximo
    ):

        texto = (
            self.campos[clave].text.strip()
            .replace(",", ".")
        )

        if not texto:
            return None

        try:

            valor = Decimal(texto)

            if not valor.is_finite():
                raise ValueError

            if not minimo <= valor <= maximo:
                raise ValueError

            if valor != valor.quantize(
                Decimal("0.000001")
            ):
                raise ValueError

        except (InvalidOperation, ValueError):

            raise ValueError(
                f"{clave.capitalize()} debe estar "
                f"entre {minimo} y {maximo}, "
                "con hasta seis decimales."
            )

        return format(valor, "f")

    def construir_datos(self):

        datos = {}

        for clave, campo in self.campos.items():

            datos[clave] = (
                campo.text.strip() or None
            )

        nombre = datos["nombre"]

        if not nombre or not 2 <= len(nombre) <= 150:

            raise ValueError(
                "El nombre debe tener entre "
                "2 y 150 caracteres."
            )

        if self.id_categoria is None:

            raise ValueError(
                "Selecciona una categoría."
            )

        datos["id_categoria"] = (
            self.id_categoria
        )

        limites = {
            "direccion": 255,
            "ciudad": 100,
            "region": 100,
            "pais": 100,
            "telefono": 30,
            "correo": 255
        }

        for clave, maximo in limites.items():

            valor = datos[clave]

            if valor and len(valor) > maximo:

                raise ValueError(
                    f"{clave.capitalize()} admite "
                    f"hasta {maximo} caracteres."
                )

        correo = datos["correo"]

        if correo and not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            correo
        ):

            raise ValueError(
                "Ingresa un correo electrónico válido."
            )

        datos["latitud"] = self.validar_coordenada(
            "latitud",
            -90,
            90
        )

        datos["longitud"] = self.validar_coordenada(
            "longitud",
            -180,
            180
        )

        if (
            (datos["latitud"] is None)
            != (datos["longitud"] is None)
        ):

            raise ValueError(
                "Completa ambas coordenadas "
                "o deja ambas vacías."
            )

        return datos

    # =====================================
    # DETECTAR CAMBIOS
    # =====================================

    def obtener_cambios(self, datos):

        cambios = {}

        for clave, valor in datos.items():

            anterior = self.datos_originales.get(
                clave
            )

            if (
                clave in ("latitud", "longitud")
                and valor is not None
                and anterior is not None
            ):

                if Decimal(valor) != Decimal(
                    str(anterior)
                ):

                    cambios[clave] = valor

            elif valor != anterior:

                cambios[clave] = valor

        return cambios

    # =====================================
    # GUARDAR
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

        cambios = self.obtener_cambios(
            datos
        )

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

        ejecutar_tarea(
            tarea=lambda: editar_establecimiento(
                app.sesion,
                id_establecimiento,
                cambios
            ),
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
    # RESPUESTA DEL BACKEND
    # =====================================

    def resultado_guardado(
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

            datos = respuesta.json()

            self.datos_originales = datos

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
                    "logo_url",
                    "activo",
                    "publicado"
                ):

                    if clave in datos:

                        establecimiento[clave] = (
                            datos[clave]
                        )

            self.lbl_establecimiento.text = (
                datos["nombre"]
            )

            self.actualizar_estado_publicacion()

            self.manager.current = "gestion"

            mostrar_dialogo(
                "Establecimiento actualizado",
                "Los cambios se guardaron correctamente."
            )

            return

        mensaje = (
            "No se pudo actualizar el establecimiento."
        )

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "No se encontró el establecimiento.",
                409: "Existe un conflicto con los datos.",
                422: "Revisa los datos ingresados.",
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
    # ESTADO DE CONTROLES
    # =====================================

    def actualizar_controles(self):

        bloqueado = (
            self.cargando
            or self.procesando
            or not self.datos_originales
            or not self.puede_editar()
        )

        for campo in self.campos.values():

            campo.disabled = bloqueado

        self.boton_categoria.disabled = bloqueado

        self.boton_guardar.disabled = bloqueado

        self.boton_volver.disabled = (
            self.procesando
        )

        self.texto_guardar.text = (
            "Guardando..."
            if self.procesando
            else "Guardar cambios"
        )
        puede_desactivar = (
            self.es_propietario()
            and bool(self.datos_originales)
            and self.datos_originales.get("activo", False)
        )

        self.seccion_desactivacion.opacity = (
            1 if puede_desactivar else 0
        )

        self.seccion_desactivacion.disabled = (
            not puede_desactivar
        )

        self.boton_desactivar.disabled = (
            bloqueado or not puede_desactivar
        )

    def limpiar(self):

        self.datos_originales = {}

        self.categorias = []

        self.id_categoria = None

        for campo in self.campos.values():

            campo.text = ""

        self.texto_categoria.text = (
            "Seleccionar categoría"
        )

        self.lbl_zona_horaria.text = ""

        self.lbl_estado.text = ""
        
    def es_propietario(self):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        return (
            membresia is not None
            and membresia["rol"] == "propietario"
        )
    
    def confirmar_desactivacion(self, *args):

        if (
            self.cargando
            or self.procesando
            or not self.es_propietario()
            or not self.datos_originales.get("activo")
            or self.dialogo_desactivacion is not None
        ):
            return

        cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        confirmar = MDButton(
            MDButtonText(
                text="Desactivar",
                theme_text_color="Custom",
                text_color=ROJO
            ),
            style="text"
        )

        cancelar.bind(
            on_release=self.cerrar_desactivacion
        )

        confirmar.bind(
            on_release=self.ejecutar_desactivacion
        )

        nombre = self.datos_originales["nombre"]

        self.dialogo_desactivacion = MDDialog(
            MDDialogHeadlineText(
                text="Desactivar establecimiento"
            ),
            MDDialogSupportingText(
                text=(
                    f"Establecimiento: {nombre}\n\n"
                    "Dejará de estar disponible en Turtly "
                    "y no podrá recibir nuevas reservas.\n\n"
                    "No se eliminarán sus datos.\n\n"
                    "¿Deseas continuar?"
                )
            ),
            MDDialogButtonContainer(
                cancelar,
                confirmar
            )
        )

        self.dialogo_desactivacion.bind(
            on_dismiss=self.desactivacion_cerrada
        )

        self.dialogo_desactivacion.open()


    def cerrar_desactivacion(self, *args):

        if self.dialogo_desactivacion is not None:

            dialogo = self.dialogo_desactivacion

            self.dialogo_desactivacion = None

            dialogo.dismiss()


    def desactivacion_cerrada(self, instancia, *args):

        if self.dialogo_desactivacion is instancia:

            self.dialogo_desactivacion = None
            
    def ejecutar_desactivacion(self, *args):

        if (
            self.procesando
            or self.cargando
            or not self.es_propietario()
        ):
            return

        self.cerrar_desactivacion()

        app = MDApp.get_running_app()

        id_establecimiento = self.id_establecimiento

        version = self.version_carga

        self.procesando = True

        self.actualizar_controles()

        ejecutar_tarea(
            tarea=lambda: desactivar_establecimiento(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.resultado_desactivacion(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_desactivacion(
                    mensaje,
                    version
                )
        )


    def resultado_desactivacion(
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

            app = MDApp.get_running_app()

            app.establecimiento_actual = None

            self.datos_originales = {}

            self.manager.current = "mis_establecimientos"

            mostrar_dialogo(
                "Establecimiento desactivado",
                "Puedes reactivarlo desde Mis establecimientos."
            )

            return

        mensaje = "No se pudo desactivar el establecimiento."

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "Solo el propietario puede desactivar.",
                404: "Establecimiento no encontrado.",
                409: "El establecimiento tiene reservas activas.",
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

            except ValueError:
                pass


        mostrar_dialogo("Error", mensaje)


    def error_desactivacion(self, mensaje, version):

        self.procesando = False

        if not self.carga_vigente(version):
            return

        self.actualizar_controles()

        mostrar_dialogo("Error", mensaje)
