from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from decimal import Decimal, InvalidOperation
import re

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

from kivy.metrics import dp

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea

from services.servicio_service import (
    crear_servicio,
    editar_servicio
)


# Color principal definido en views.estilos.

class FormularioServicioScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.procesando = False
        self.modo = "crear"
        self.servicio_actual = None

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
            height=dp(70),
            md_bg_color=AZUL,
            padding=[dp(10), 0, dp(10), 0]
        )

        self.boton_volver = MDIconButton(
            icon="arrow-left",
            theme_icon_color="Custom",
            icon_color=BLANCO,
            pos_hint={"center_y": 0.5},
            size_hint=(None, None),
            size=(dp(40), dp(40))
        )

        self.boton_volver.bind(
            on_release=self.volver
        )

        header.add_widget(self.boton_volver)

        titulos = MDBoxLayout(
            orientation="vertical",
            padding=[0, dp(10), 0, dp(10)]
        )

        self.lbl_establecimiento = MDLabel(
            text="",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        self.lbl_titulo = MDLabel(
            text="Nuevo servicio",
            halign="center",
            bold=True,
            theme_text_color="Custom",
            text_color=BLANCO
        )

        titulos.add_widget(self.lbl_establecimiento)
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

        scroll = MDScrollView()

        contenido = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(20),
            spacing=dp(20)
        )

        contenido.add_widget(
            MDLabel(
                text="Información del servicio",
                bold=True,
                adaptive_height=True
            )
        )

        self.campo_nombre = self.crear_campo(
            "Nombre *"
        )

        self.campo_descripcion = self.crear_campo(
            "Descripción"
        )

        self.campo_duracion = self.crear_campo(
            "Duración en minutos *"
        )

        self.campo_duracion.input_filter = "int"

        self.campo_precio = self.crear_campo(
            "Precio *"
        )

        self.campo_moneda = self.crear_campo(
            "Moneda *"
        )

        self.campos = [
            self.campo_nombre,
            self.campo_descripcion,
            self.campo_duracion,
            self.campo_precio,
            self.campo_moneda
        ]

        contenido.add_widget(self.campo_nombre)
        contenido.add_widget(self.campo_descripcion)
        contenido.add_widget(self.campo_duracion)

        fila_precio = MDBoxLayout(
            orientation="horizontal",
            adaptive_height=True,
            spacing=dp(10)
        )

        self.campo_precio.size_hint_x = 0.65
        self.campo_moneda.size_hint_x = 0.35

        fila_precio.add_widget(self.campo_precio)
        fila_precio.add_widget(self.campo_moneda)

        contenido.add_widget(fila_precio)

        contenido.add_widget(
            MDLabel(
                text="Un precio de 0 corresponde a un servicio gratuito.",
                adaptive_height=True,
                theme_text_color="Secondary"
            )
        )

        scroll.add_widget(contenido)
        layout.add_widget(scroll)

        # =====================================
        # BOTÓN GUARDAR
        # =====================================

        footer = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            md_bg_color=AZUL,
            padding=dp(15)
        )

        footer.add_widget(MDBoxLayout())

        self.texto_guardar = MDButtonText(
            text="Guardar servicio",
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

        self.limpiar()

    # =====================================
    # COMPONENTES
    # =====================================

    def crear_campo(self, titulo):

        return MDTextField(
            MDTextFieldHintText(text=titulo), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False,
            size_hint_y=None,
            height=dp(56)
        )

    # =====================================
    # PREPARACIÓN DEL FORMULARIO
    # =====================================

    def preparar_creacion(self):

        self.modo = "crear"
        self.servicio_actual = None

    def preparar_edicion(self, servicio):

        self.modo = "editar"
        self.servicio_actual = servicio.copy()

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

        if self.modo == "editar" and self.servicio_actual:

            servicio = self.servicio_actual

            self.lbl_titulo.text = "Editar servicio"
            self.texto_guardar.text = "Guardar cambios"

            self.campo_nombre.text = servicio["nombre"]

            self.campo_descripcion.text = (
                servicio.get("descripcion") or ""
            )

            self.campo_duracion.text = str(
                servicio["duracion_minutos"]
            )

            self.campo_precio.text = str(
                servicio["precio"]
            )

            self.campo_moneda.text = servicio["moneda"]

        else:

            self.lbl_titulo.text = "Nuevo servicio"
            self.texto_guardar.text = "Guardar servicio"

    # =====================================
    # VALIDACIÓN Y GUARDADO
    # =====================================

    def guardar(self, *args):

        if self.procesando:
            return

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual

        if membresia is None:
            return

        if membresia["rol"] not in [
            "propietario",
            "administrador"
        ]:

            mostrar_dialogo(
                "Error",
                "No tienes permisos para modificar servicios."
            )
            return

        nombre = self.campo_nombre.text.strip()

        descripcion = (
            self.campo_descripcion.text.strip()
            or None
        )

        duracion = self.campo_duracion.text.strip()

        precio_texto = (
            self.campo_precio.text.strip()
            .replace(",", ".")
        )

        moneda = (
            self.campo_moneda.text.strip().upper()
        )

        # Validar nombre

        if not nombre or len(nombre) > 150:

            mostrar_dialogo(
                "Error",
                "El nombre debe tener entre 1 y 150 caracteres."
            )
            return

        # Validar duración

        if (
            not duracion.isdecimal()
            or not 1 <= int(duracion) <= 1440
        ):

            mostrar_dialogo(
                "Error",
                "La duración debe estar entre 1 y 1440 minutos."
            )
            return

        # Validar precio

        try:

            precio = Decimal(precio_texto)

            if not precio.is_finite() or precio < 0:
                raise ValueError

            if precio > Decimal("9999999999.99"):
                raise ValueError

        except (InvalidOperation, ValueError):

            mostrar_dialogo(
                "Error",
                "Ingresa un precio válido mayor o igual a cero."
            )
            return

        try:

            if precio != precio.quantize(Decimal("0.01")):

                mostrar_dialogo(
                    "Error",
                    "El precio admite hasta dos decimales."
                )
                return

        except InvalidOperation:

            mostrar_dialogo(
                "Error",
                "El precio ingresado no es válido."
            )
            return

        # Validar moneda

        if not re.fullmatch(r"[A-Z]{3}", moneda):

            mostrar_dialogo(
                "Error",
                "La moneda debe contener tres letras. Ejemplo: CLP."
            )
            return

        datos = {
            "nombre": nombre,
            "descripcion": descripcion,
            "duracion_minutos": int(duracion),
            "precio": format(precio, "f"),
            "moneda": moneda
        }

        id_establecimiento = membresia[
            "establecimiento"
        ]["id_establecimiento"]

        # Modo edición

        if self.modo == "editar":

            if self.servicio_actual is None:
                return

            id_servicio = self.servicio_actual[
                "id_servicio"
            ]

            anteriores = self.servicio_actual.copy()

            anteriores["precio"] = format(
                Decimal(str(anteriores["precio"])),
                "f"
            )

            cambios = {}

            for campo, valor in datos.items():

                if campo == "precio":

                    if Decimal(valor) != Decimal(anteriores[campo]):
                        cambios[campo] = valor

                elif valor != anteriores.get(campo):

                    cambios[campo] = valor

            if not cambios:

                mostrar_dialogo(
                    "Información",
                    "No se realizaron cambios."
                )
                return

            tarea = lambda: editar_servicio(
                app.sesion,
                id_establecimiento,
                id_servicio,
                cambios
            )

        # Modo creación

        else:

            tarea = lambda: crear_servicio(
                app.sesion,
                id_establecimiento,
                datos
            )

        self.cambiar_estado(True)

        ejecutar_tarea(
            tarea=tarea,
            al_completar=self.resultado_guardado,
            al_error=self.error_guardado
        )

    # =====================================
    # RESPUESTA DEL BACKEND
    # =====================================

    def resultado_guardado(self, respuesta):

        self.cambiar_estado(False)

        if respuesta is None:

            mostrar_dialogo(
                "Error",
                "No existe una sesión activa."
            )
            return

        codigo_esperado = (
            200 if self.modo == "editar" else 201
        )

        if respuesta.status_code == codigo_esperado:

            if self.modo == "editar":

                titulo = "Servicio actualizado"
                mensaje = "Los cambios se guardaron correctamente."

            else:

                titulo = "Servicio creado"
                mensaje = "El servicio se creó correctamente."

            self.limpiar()
            self.preparar_creacion()

            self.manager.current = "servicios"

            mostrar_dialogo(titulo, mensaje)

            return

        mensajes = {
            401: "La sesión no es válida.",
            403: "No tienes permisos.",
            404: "No se encontró el servicio.",
            409: "Existe un conflicto con el servicio.",
            422: "Revisa los datos ingresados.",
            429: "Demasiadas solicitudes. Intenta más tarde."
        }

        mensaje = mensajes.get(
            respuesta.status_code,
            "No se pudo guardar el servicio."
        )

        if respuesta.status_code == 409:

            try:

                detalle = respuesta.json().get("detail")

                if isinstance(detalle, str):
                    mensaje = detalle

            except ValueError:
                pass

        print("HTTP:", respuesta.status_code)
        print("Respuesta:", respuesta.text)

        mostrar_dialogo("Error", mensaje)

    def error_guardado(self, mensaje):

        self.cambiar_estado(False)

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # ESTADO DEL FORMULARIO
    # =====================================

    def cambiar_estado(self, procesando):

        self.procesando = procesando

        self.boton_guardar.disabled = procesando
        self.boton_volver.disabled = procesando

        for campo in self.campos:

            campo.disabled = procesando

    def limpiar(self):

        self.campo_nombre.text = ""
        self.campo_descripcion.text = ""
        self.campo_duracion.text = "60"
        self.campo_precio.text = "0"
        self.campo_moneda.text = "CLP"

    def volver(self, *args):

        if self.procesando:
            return

        self.limpiar()
        self.preparar_creacion()

        self.manager.current = "servicios"