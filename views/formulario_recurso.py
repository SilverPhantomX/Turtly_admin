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
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)
from kivy.metrics import dp

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea
from services.recurso_service import (crear_recurso, editar_recurso)


# Color principal definido en views.estilos.

class FormularioRecursoScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.procesando = False
        
        self.modo = "crear"
        self.recurso_actual = None

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # Encabezado
        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(70),
            padding=dp(8),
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

        titulos = MDBoxLayout(
            orientation="vertical"
        )

        self.lbl_establecimiento = MDLabel(
            text="",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        self.lbl_titulo = MDLabel(
            text="Nuevo recurso",
            halign="center",
            bold=True,
            theme_text_color="Custom",
            text_color=BLANCO
        )

        titulos.add_widget(self.lbl_establecimiento)
        titulos.add_widget(self.lbl_titulo)

        header.add_widget(self.boton_volver)
        header.add_widget(titulos)

        header.add_widget(
            MDBoxLayout(
                size_hint_x=None,
                width=dp(40)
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
            MDLabel(
                text="Información del recurso",
                bold=True,
                adaptive_height=True
            )
        )

        self.campo_nombre = self.crear_campo(
            "Nombre *"
        )

        self.campo_tipo = self.crear_campo(
            "Tipo de recurso *"
        )

        self.campo_capacidad = self.crear_campo(
            "Capacidad *"
        )

        self.campo_capacidad.input_filter = "int"
        self.campo_capacidad.text = "1"

        self.campo_descripcion = self.crear_campo(
            "Descripción"
        )


        self.campos = [
            self.campo_nombre,
            self.campo_tipo,
            self.campo_capacidad,
            self.campo_descripcion
        ]

        for campo in self.campos:
            contenido.add_widget(campo)

        scroll.add_widget(contenido)
        layout.add_widget(scroll)

        # Botón inferior
        footer = MDBoxLayout(
            size_hint_y=None,
            height=dp(70),
            padding=dp(15),
            md_bg_color=AZUL
        )

        self.texto_guardar = MDButtonText(
            text="Guardar recurso",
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

        layout.add_widget(footer)

        self.add_widget(layout)

    def crear_campo(self, texto):

        return MDTextField(
            MDTextFieldHintText(text=texto), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined"
        )

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
    
        if membresia is None:
            return
    
        establecimiento = membresia["establecimiento"]
    
        self.lbl_establecimiento.text = establecimiento["nombre"]
    
        self.limpiar()
    
        if self.modo == "editar" and self.recurso_actual:
        
            recurso = self.recurso_actual
    
            self.lbl_titulo.text = "Editar recurso"
            self.texto_guardar.text = "Guardar cambios"
    
            self.campo_nombre.text = recurso["nombre"]
            self.campo_tipo.text = recurso["tipo"]
            self.campo_capacidad.text = str(recurso["capacidad"])
    
            self.campo_descripcion.text = (
                recurso.get("descripcion") or ""
            )
    
        else:
        
            self.lbl_titulo.text = "Nuevo recurso"
            self.texto_guardar.text = "Guardar recurso"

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
                "No tienes permisos para modificar recursos."
            )
            return

        nombre = self.campo_nombre.text.strip()
        tipo = self.campo_tipo.text.strip()
        capacidad = self.campo_capacidad.text.strip()

        if not nombre or not tipo:

            mostrar_dialogo(
                "Error",
                "Completa los campos obligatorios."
            )
            return

        if not capacidad.isdecimal() or int(capacidad) < 1:

            mostrar_dialogo(
                "Error",
                "La capacidad debe ser mayor que cero."
            )
            return

        datos = {
            "nombre": nombre,
            "tipo": tipo,
            "capacidad": int(capacidad),
            "descripcion": (
                self.campo_descripcion.text.strip()
                or None
            )
        }

        id_establecimiento = membresia[
            "establecimiento"
        ]["id_establecimiento"]

        if self.modo == "editar":

            if self.recurso_actual is None:
                return

            id_recurso = self.recurso_actual["id_recurso"]

            # Enviar únicamente los campos modificados
            datos = {
                campo: valor
                for campo, valor in datos.items()
                if valor != self.recurso_actual.get(campo)
            }

            if not datos:
                mostrar_dialogo(
                    "Información",
                    "No se realizaron cambios."
                )
                return

            tarea = lambda: editar_recurso(
                app.sesion,
                id_establecimiento,
                id_recurso,
                datos
            )

        else:

            tarea = lambda: crear_recurso(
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

                titulo = "Recurso actualizado"
                mensaje = "Los cambios se guardaron correctamente."

            else:

                titulo = "Recurso creado"
                mensaje = "El recurso se creó correctamente."

            self.limpiar()
            self.preparar_creacion()

            self.manager.current = "recursos"

            mostrar_dialogo(titulo, mensaje)

            return

        mensajes = {
            401: "La sesión no es válida.",
            403: "No tienes permisos.",
            404: "No se encontró el recurso.",
            409: "Existe un conflicto con el recurso.",
            422: "Revisa los datos ingresados.",
            429: "Demasiadas solicitudes. Intenta más tarde."
        }

        print("Estado HTTP:", respuesta.status_code)
        print("Respuesta del backend:", respuesta.text)

        mostrar_dialogo(
            "Error",
            mensajes.get(
                respuesta.status_code,
                "No se pudo guardar el recurso."
            )
        )

    def error_guardado(self, mensaje):

        self.cambiar_estado(False)

        mostrar_dialogo("Error", mensaje)

    def cambiar_estado(self, procesando):

        self.procesando = procesando

        self.boton_guardar.disabled = procesando
        self.boton_volver.disabled = procesando

        for campo in self.campos:
            campo.disabled = procesando

    def limpiar(self):

        self.campo_nombre.text = ""
        self.campo_tipo.text = ""
        self.campo_capacidad.text = "1"
        self.campo_descripcion.text = ""

    def volver(self, *args):

        if self.procesando:
            return
    
        self.limpiar()
        self.preparar_creacion()
    
        self.manager.current = "recursos"
        
    def preparar_creacion(self):

        self.modo = "crear"
        self.recurso_actual = None


    def preparar_edicion(self, recurso):

        self.modo = "editar"
        self.recurso_actual = recurso.copy()