from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText
from kivymd.uix.menu import MDDropdownMenu
from kivy.metrics import dp

from services.tareas import ejecutar_tarea
from services.api_client import APIClient
from services.establecimiento_service import crear_establecimiento
from views.componentes import mostrar_dialogo


# Color principal definido en views.estilos.

class CrearEstablecimientoScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.api = APIClient()
        self.procesando = False
        self.cargando_categorias = False

        self.categorias = []
        self.id_categoria = None
        self.menu = None

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # Header
        header = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL
        )

        header.add_widget(
            MDLabel(
                text="Nuevo establecimiento",
                halign="center",
                bold=True,
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        layout.add_widget(header)

        # Contenido
        scroll = MDScrollView()

        contenido = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(20),
            spacing=dp(20)
        )

        contenido.add_widget(
            self.crear_titulo("Información general")
        )

        self.campo_nombre = self.crear_campo("Nombre *")
        contenido.add_widget(self.campo_nombre)

        # Selector de categoría
        self.texto_categoria = MDButtonText(
            text="Seleccionar categoría *"
        )

        self.boton_categoria = MDButton(
            self.texto_categoria,
            style="outlined",
            pos_hint={"center_x": 0.5}
        )

        self.boton_categoria.bind(
            on_release=self.abrir_categorias
        )

        contenido.add_widget(self.boton_categoria)

        self.campo_descripcion = self.crear_campo(
            "Descripción"
        )

        contenido.add_widget(self.campo_descripcion)

        # Ubicación
        contenido.add_widget(
            self.crear_titulo("Ubicación")
        )

        self.campo_direccion = self.crear_campo("Dirección")
        self.campo_ciudad = self.crear_campo("Ciudad")
        self.campo_region = self.crear_campo("Región")
        self.campo_pais = self.crear_campo("País")

        self.campo_pais.text = "Chile"

        contenido.add_widget(self.campo_direccion)
        contenido.add_widget(self.campo_ciudad)
        contenido.add_widget(self.campo_region)
        contenido.add_widget(self.campo_pais)

        # Contacto
        contenido.add_widget(
            self.crear_titulo("Contacto")
        )

        self.campo_telefono = self.crear_campo("Teléfono")
        self.campo_correo = self.crear_campo("Correo de contacto")

        contenido.add_widget(self.campo_telefono)
        contenido.add_widget(self.campo_correo)

        # Botón crear
        self.boton_crear = MDButton(
            MDButtonText(text="Crear establecimiento"),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_x": 0.5}
        )

        self.boton_crear.bind(
            on_release=self.guardar_establecimiento
        )

        contenido.add_widget(self.boton_crear)

        scroll.add_widget(contenido)
        layout.add_widget(scroll)

        # Footer
        footer = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL,
            padding=dp(10)
        )

        self.boton_volver = MDButton(
            MDButtonText(
                text="Volver",
                theme_text_color="Custom",
                text_color=BLANCO
            ),
            style="text",
            pos_hint={"center_y": 0.5}
        )

        self.boton_volver.bind(
            on_release=self.volver
        )

        footer.add_widget(self.boton_volver)

        layout.add_widget(footer)

        self.add_widget(layout)

    def crear_campo(self, texto):

        return MDTextField(
            MDTextFieldHintText(text=texto), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined"
        )

    def crear_titulo(self, texto):

        return MDLabel(
            text=texto,
            bold=True,
            adaptive_height=True
        )

    def on_pre_enter(self, *args):

        self.cargar_categorias()

    def cargar_categorias(self):

        if self.cargando_categorias:
            return

        self.cargando_categorias = True

        ejecutar_tarea(
            tarea=lambda: self.api.get("/categorias"),
            al_completar=self.resultado_categorias,
            al_error=self.error_categorias
        )

    def resultado_categorias(self, respuesta):

        self.cargando_categorias = False

        if respuesta.status_code != 200:
            self.error_categorias(
                "No se pudieron cargar las categorías."
            )
            return

        self.categorias = respuesta.json()

    def error_categorias(self, mensaje):

        self.cargando_categorias = False

        if self.manager.current == self.name:
            mostrar_dialogo("Error", mensaje)

    def abrir_categorias(self, *args):

        if not self.categorias:
            mostrar_dialogo(
                "Categorías",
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
            items=items
        )

        self.menu.open()

    def seleccionar_categoria(self, categoria):

        self.id_categoria = categoria["id_categoria"]

        self.texto_categoria.text = categoria["nombre"]

        if self.menu:
            self.menu.dismiss()

    def guardar_establecimiento(self, *args):

        if self.procesando:
            return

        nombre = self.campo_nombre.text.strip()

        if not nombre:
            mostrar_dialogo(
                "Error",
                "Debes ingresar el nombre."
            )
            return

        if self.id_categoria is None:
            mostrar_dialogo(
                "Error",
                "Debes seleccionar una categoría."
            )
            return

        datos = {
            "nombre": nombre,
            "id_categoria": self.id_categoria,
            "descripcion": self.campo_descripcion.text.strip() or None,
            "direccion": self.campo_direccion.text.strip() or None,
            "ciudad": self.campo_ciudad.text.strip() or None,
            "region": self.campo_region.text.strip() or None,
            "pais": self.campo_pais.text.strip() or "Chile",
            "telefono": self.campo_telefono.text.strip() or None,
            "correo": self.campo_correo.text.strip() or None
        }

        app = MDApp.get_running_app()

        self.cambiar_estado(True)

        ejecutar_tarea(
            tarea=lambda: crear_establecimiento(
                app.sesion,
                datos
            ),
            al_completar=self.resultado_creacion,
            al_error=self.error_creacion
        )

    def cambiar_estado(self, procesando):

        self.procesando = procesando
        self.boton_crear.disabled = procesando
        self.boton_volver.disabled = procesando
        self.boton_categoria.disabled = procesando

    def resultado_creacion(self, respuesta):

        self.cambiar_estado(False)

        if respuesta is None:
            mostrar_dialogo(
                "Error",
                "No existe una sesión activa."
            )
            return

        if respuesta.status_code == 201:

            self.limpiar()

            self.manager.current = "mis_establecimientos"

            mostrar_dialogo(
                "Establecimiento creado",
                "El establecimiento se creó correctamente."
            )

            return

        if respuesta.status_code == 422:
            mostrar_dialogo(
                "Error",
                "Revisa los datos ingresados."
            )
            return

        if respuesta.status_code == 409:
            mostrar_dialogo(
                "Error",
                "Existe un conflicto con los datos ingresados."
            )
            return

        mostrar_dialogo(
            "Error",
            "No se pudo crear el establecimiento."
        )

    def error_creacion(self, mensaje):

        self.cambiar_estado(False)

        mostrar_dialogo("Error", mensaje)

    def limpiar(self):

        self.campo_nombre.text = ""
        self.campo_descripcion.text = ""
        self.campo_direccion.text = ""
        self.campo_ciudad.text = ""
        self.campo_region.text = ""
        self.campo_pais.text = "Chile"
        self.campo_telefono.text = ""
        self.campo_correo.text = ""

        self.id_categoria = None

        self.texto_categoria.text = "Seleccionar categoría *"

    def volver(self, *args):

        if self.procesando:
            return

        self.limpiar()

        self.manager.current = "mis_establecimientos"