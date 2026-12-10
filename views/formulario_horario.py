from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from datetime import time
from kivy.uix.gridlayout import GridLayout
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
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)

from kivy.metrics import dp
from kivy.clock import Clock

from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea
from services.recurso_service import obtener_recursos

from services.horario_service import (
    crear_horario,
    crear_horarios_masivos,
    editar_horario
)


# Color principal definido en views.estilos.

DIAS = {
    1: "Lun",
    2: "Mar",
    3: "Mié",
    4: "Jue",
    5: "Vie",
    6: "Sáb",
    7: "Dom"
}


class FormularioHorarioScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.modo = "crear"

        self.horario_actual = None
        self.recurso_actual = None

        self.recursos = []
        self.ids_recursos = set()
        self.dias_seleccionados = set()

        self.filas_recursos = {}
        self.checks_recursos = {}
        self.botones_dias = {}

        self.cargando = False
        self.procesando = False
        self.version_carga = 0
        self.evento_busqueda = None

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

        self.lbl_titulo = MDLabel(
            text="Nuevo horario",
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

        contenido = MDBoxLayout(
            orientation="vertical",
            padding=dp(10),
            spacing=dp(5)
        )
        
        self.lbl_recursos = MDLabel(
            text="Recursos seleccionados: 0",
            bold=True,
            size_hint_y=None,
            height=dp(28)
        )
        
        contenido.add_widget(self.lbl_recursos)
        
        # Buscador y acciones
        fila_busqueda = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(64),
            spacing=dp(8)
        )
        
        self.buscador = MDTextField(
            MDTextFieldHintText(
                text="Buscar recurso"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False,
            size_hint=(0.55, None),
            height=dp(56),
            pos_hint={"center_y": 0.5}
        )
        
        self.buscador.bind(
            text=self.programar_busqueda
        )
        
        fila_busqueda.add_widget(self.buscador)
        
        acciones = MDBoxLayout(
            orientation="vertical",
            size_hint_x=0.45,
            spacing=dp(2)
        )
        
        self.boton_seleccionar = MDButton(
            MDButtonText(
                text="Seleccionar todo"
            ),
            style="outlined",
            size_hint=(1, None),
            height=dp(30)
        )
        
        self.boton_seleccionar.bind(
            on_release=self.seleccionar_visibles
        )
        
        self.boton_limpiar = MDButton(
            MDButtonText(text="Limpiar"),
            style="text",
            size_hint=(1, None),
            height=dp(30)
        )
        
        self.boton_limpiar.bind(
            on_release=self.limpiar_seleccion
        )
        
        acciones.add_widget(self.boton_seleccionar)
        acciones.add_widget(self.boton_limpiar)
        
        fila_busqueda.add_widget(acciones)
        
        contenido.add_widget(fila_busqueda)

        self.lista_recursos = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(2)
        )

        self.lista_recursos.bind(
            minimum_height=self.lista_recursos.setter("height")
        )

        scroll_recursos = MDScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            do_scroll_y=True,
            bar_width=dp(4)
        )

        scroll_recursos.add_widget(
            self.lista_recursos
        )

        contenido.add_widget(scroll_recursos)

        # =====================================
        # DÍAS DE LA SEMANA
        # =====================================

        fila_resumen = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(28),
            spacing=dp(5)
        )

        fila_resumen.add_widget(
            MDLabel(
                text="Días de la semana",
                bold=True,
                size_hint_x=0.55
            )
        )

        self.lbl_resumen = MDLabel(
            text="Horarios: 0",
            halign="right",
            size_hint_x=0.45
        )

        fila_resumen.add_widget(self.lbl_resumen)

        contenido.add_widget(fila_resumen)

        fila_dias = GridLayout(
            cols=7,
            size_hint_y=None,
            height=dp(40),
            spacing=dp(3)
        )
        
        for numero, nombre in DIAS.items():
        
            texto = MDButtonText(
            text=nombre,
            theme_text_color="Custom",
            text_color=AZUL,
            theme_font_size="Custom",
            font_size=dp(12)
        )
                
            boton = MDButton(
            texto,
            style="filled",
            theme_width="Custom",
            theme_height="Custom",
            theme_bg_color="Custom",
            md_bg_color=BLANCO,
            theme_line_color="Custom",
            line_color=AZUL,
            size_hint=(1, 1)
        )
        
            boton.bind(
                on_release=lambda *args, d=numero:
                    self.cambiar_dia(d)
            )
        
            self.botones_dias[numero] = (
                boton,
                texto
            )
        
            fila_dias.add_widget(boton)
        
        contenido.add_widget(fila_dias)

        # =====================================
        # HORAS
        # =====================================

        fila_horas = MDBoxLayout(
            size_hint_y=None,
            height=dp(64),
            spacing=dp(10)
        )

        self.campo_apertura = MDTextField(
            MDTextFieldHintText(
                text="Apertura (HH:MM)"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False
        )

        self.campo_cierre = MDTextField(
            MDTextFieldHintText(
                text="Cierre (HH:MM)"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            multiline=False
        )

        fila_horas.add_widget(
            self.campo_apertura
        )

        fila_horas.add_widget(
            self.campo_cierre
        )

        contenido.add_widget(fila_horas)

        layout.add_widget(contenido)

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
            text="Guardar horarios",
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

        self.actualizar_resumen()

    # =====================================
    # PREPARAR FORMULARIO
    # =====================================

    def preparar_creacion(self, recurso=None):

        self.modo = "crear"
        self.horario_actual = None
        self.recurso_actual = recurso

    def preparar_edicion(self, horario, recurso):

        self.modo = "editar"
        self.horario_actual = horario.copy()
        self.recurso_actual = recurso.copy()

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual

        if membresia is None:
            return

        self.lbl_establecimiento.text = (
            membresia["establecimiento"]["nombre"]
        )

        self.limpiar()

        if self.modo == "editar":

            self.lbl_titulo.text = "Editar horario"
            self.texto_guardar.text = "Guardar cambios"

            horario = self.horario_actual

            self.ids_recursos.add(
                horario["id_recurso"]
            )

            self.dias_seleccionados.add(
                horario["dia_semana"]
            )

            self.campo_apertura.text = (
                horario["hora_apertura"]
            )

            self.campo_cierre.text = (
                horario["hora_cierre"]
            )

            self.recursos = [
                self.recurso_actual
            ]

            self.construir_filas()
            self.mostrar_recursos()

        else:

            self.lbl_titulo.text = "Nuevo horario"
            self.texto_guardar.text = "Guardar horarios"

            if (
                self.recurso_actual
                and self.recurso_actual["activo"]
            ):

                self.ids_recursos.add(
                    self.recurso_actual["id_recurso"]
                )

            self.cargar_recursos()

        self.actualizar_dias()
        self.actualizar_controles()
        self.actualizar_resumen()

    def on_leave(self, *args):

        self.version_carga += 1

        if self.evento_busqueda is not None:

            self.evento_busqueda.cancel()
            self.evento_busqueda = None

    # =====================================
    # CARGAR RECURSOS
    # =====================================

    def cargar_recursos(self):

        app = MDApp.get_running_app()

        id_establecimiento = app.establecimiento_actual[
            "establecimiento"
        ]["id_establecimiento"]

        self.version_carga += 1
        version = self.version_carga

        self.cargando = True

        self.actualizar_controles()
        self.actualizar_resumen()

        ejecutar_tarea(
            tarea=lambda: obtener_recursos(
                app.sesion,
                id_establecimiento
            ),
            al_completar=lambda respuesta:
                self.resultado_recursos(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_recursos(
                    mensaje,
                    version
                )
        )

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "formulario_horario"
        )

    def resultado_recursos(self, respuesta, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        if (
            respuesta is None
            or respuesta.status_code != 200
        ):

            self.error_recursos(
                "No se pudieron cargar los recursos.",
                version
            )
            return

        self.recursos = sorted(
            [
                r for r in respuesta.json()
                if r["activo"]
            ],
            key=lambda r: r["nombre"].casefold()
        )

        ids_disponibles = {
            r["id_recurso"]
            for r in self.recursos
        }

        self.ids_recursos.intersection_update(
            ids_disponibles
        )

        self.construir_filas()
        self.mostrar_recursos()

        self.actualizar_controles()
        self.actualizar_resumen()

    def error_recursos(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.ids_recursos.clear()

        self.actualizar_controles()
        self.actualizar_resumen()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # LISTADO DE RECURSOS
    # =====================================

    def construir_filas(self):

        self.lista_recursos.clear_widgets()

        self.filas_recursos.clear()
        self.checks_recursos.clear()

        for recurso in self.recursos:

            identificador = recurso["id_recurso"]

            fila = MDBoxLayout(
                size_hint_y=None,
                height=dp(44),
                spacing=dp(5)
            )

            checkbox = MDCheckbox(
                size_hint=(None, None),
                size=(dp(44), dp(44)),
                active=identificador in self.ids_recursos,
                disabled=self.modo == "editar"
            )

            checkbox.bind(
                active=lambda instancia, activo, i=identificador:
                    self.cambiar_recurso(i, activo)
            )

            fila.add_widget(checkbox)

            fila.add_widget(
                MDLabel(
                    text=recurso["nombre"]
                )
            )

            self.filas_recursos[identificador] = fila

            self.checks_recursos[identificador] = checkbox

    def recursos_visibles(self):

        busqueda = (
            self.buscador.text.strip().casefold()
        )

        return [
            recurso
            for recurso in self.recursos
            if busqueda in recurso["nombre"].casefold()
        ]

    def mostrar_recursos(self):

        self.lista_recursos.clear_widgets()

        for recurso in self.recursos_visibles():

            identificador = recurso["id_recurso"]

            self.lista_recursos.add_widget(
                self.filas_recursos[identificador]
            )

    def programar_busqueda(self, *args):

        if self.evento_busqueda is not None:
            self.evento_busqueda.cancel()

        self.evento_busqueda = Clock.schedule_once(
            self.ejecutar_busqueda,
            0.25
        )

    def ejecutar_busqueda(self, dt):

        self.evento_busqueda = None

        self.mostrar_recursos()

    # =====================================
    # SELECCIÓN DE RECURSOS
    # =====================================

    def cambiar_recurso(self, identificador, activo):

        if self.procesando or self.modo == "editar":
            return

        if activo:

            self.ids_recursos.add(identificador)

        else:

            self.ids_recursos.discard(identificador)

        self.actualizar_resumen()

    def seleccionar_visibles(self, *args):

        if (
            self.procesando
            or self.cargando
            or self.modo == "editar"
        ):
            return

        for recurso in self.recursos_visibles():

            identificador = recurso["id_recurso"]

            self.checks_recursos[
                identificador
            ].active = True

        self.actualizar_resumen()

    def limpiar_seleccion(self, *args):

        if self.procesando or self.modo == "editar":
            return

        for checkbox in self.checks_recursos.values():

            checkbox.active = False

        self.ids_recursos.clear()

        self.actualizar_resumen()

    # =====================================
    # SELECCIÓN DE DÍAS
    # =====================================

    def cambiar_dia(self, dia):

        if self.procesando:
            return

        if self.modo == "editar":

            self.dias_seleccionados = {dia}

        elif dia in self.dias_seleccionados:

            self.dias_seleccionados.remove(dia)

        else:

            self.dias_seleccionados.add(dia)

        self.actualizar_dias()
        self.actualizar_resumen()

    def actualizar_dias(self):

        for dia, (boton, texto) in self.botones_dias.items():

            seleccionado = (
                dia in self.dias_seleccionados
            )

            boton.md_bg_color = (
                AZUL if seleccionado else BLANCO
            )

            texto.text_color = (
                BLANCO if seleccionado else AZUL
            )

    def actualizar_resumen(self):

        cantidad_recursos = len(self.ids_recursos)
        cantidad_dias = len(self.dias_seleccionados)
    
        total = cantidad_recursos * cantidad_dias
    
        self.lbl_recursos.text = (
            f"Recursos seleccionados: {cantidad_recursos}"
        )
    
        self.lbl_resumen.text = (
            f"Horarios: {total}"
        )
    
        self.boton_guardar.disabled = (
            total == 0
            or self.procesando
            or self.cargando
        )

    # =====================================
    # VALIDACIÓN Y GUARDADO
    # =====================================

    def guardar(self, *args):

        if self.procesando or self.cargando:
            return

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual

        if membresia is None:
            return

        if membresia["rol"] not in (
            "propietario",
            "administrador"
        ):

            mostrar_dialogo(
                "Error",
                "No tienes permisos."
            )
            return

        recursos = sorted(
            self.ids_recursos
        )

        dias = sorted(
            self.dias_seleccionados
        )

        if not recursos or not dias:

            mostrar_dialogo(
                "Error",
                "Selecciona al menos un recurso y un día."
            )
            return

        if len(recursos) > 100:

            mostrar_dialogo(
                "Error",
                "Puedes seleccionar hasta 100 recursos."
            )
            return

        try:

            apertura = time.fromisoformat(
                self.campo_apertura.text.strip()
            )

            cierre = time.fromisoformat(
                self.campo_cierre.text.strip()
            )

            if (
                apertura.tzinfo is not None
                or cierre.tzinfo is not None
            ):
                raise ValueError

        except ValueError:

            mostrar_dialogo(
                "Error",
                "Ingresa horas válidas. Ejemplo: 09:00."
            )
            return

        if cierre <= apertura:

            mostrar_dialogo(
                "Error",
                "La hora de cierre debe ser posterior a la apertura."
            )
            return

        datos_horas = {
            "hora_apertura": apertura.isoformat(),
            "hora_cierre": cierre.isoformat()
        }

        id_establecimiento = membresia[
            "establecimiento"
        ]["id_establecimiento"]

        # EDICIÓN

        if self.modo == "editar":

            horario = self.horario_actual

            datos = {
                "dia_semana": dias[0],
                **datos_horas
            }

            datos = {
                campo: valor
                for campo, valor in datos.items()
                if valor != horario.get(campo)
            }

            if not datos:

                mostrar_dialogo(
                    "Información",
                    "No se realizaron cambios."
                )
                return

            tarea = lambda: editar_horario(
                app.sesion,
                id_establecimiento,
                horario["id_horario"],
                datos
            )

        # CREACIÓN INDIVIDUAL

        elif len(recursos) == 1 and len(dias) == 1:

            datos = {
                "dia_semana": dias[0],
                **datos_horas
            }

            tarea = lambda: crear_horario(
                app.sesion,
                id_establecimiento,
                recursos[0],
                datos
            )

        # CREACIÓN MASIVA

        else:

            datos = {
                "ids_recursos": recursos,
                "dias_semana": dias,
                **datos_horas
            }

            tarea = lambda: crear_horarios_masivos(
                app.sesion,
                id_establecimiento,
                datos
            )

        self.procesando = True

        self.actualizar_controles()
        self.actualizar_resumen()

        ejecutar_tarea(
            tarea=tarea,
            al_completar=self.resultado_guardado,
            al_error=self.error_guardado
        )

    # =====================================
    # RESPUESTA DEL BACKEND
    # =====================================

    def resultado_guardado(self, respuesta):

        self.procesando = False

        self.actualizar_controles()
        self.actualizar_resumen()

        if (
            respuesta is not None
            and respuesta.status_code == 200
        ):

            resultado = respuesta.json()

            if self.modo == "editar":

                mensaje = (
                    "El horario se actualizó correctamente."
                )

            elif isinstance(resultado, list):

                mensaje = (
                    f"Horarios procesados: {len(resultado)}."
                )

            else:

                mensaje = (
                    "El horario se creó correctamente."
                )

            self.limpiar()
            self.preparar_creacion()

            self.manager.current = "horarios"

            mostrar_dialogo(
                "Operación exitosa",
                mensaje
            )
            return

        mensaje = "No se pudieron guardar los horarios."

        if respuesta is not None:

            mensajes = {
                401: "La sesión no es válida.",
                403: "No tienes permisos.",
                404: "No se encontró el recurso u horario.",
                409: "Existe una superposición con otro horario.",
                422: "Revisa los datos ingresados.",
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

            print("HTTP:", respuesta.status_code)
            print("Respuesta:", respuesta.text)

        mostrar_dialogo("Error", mensaje)

    def error_guardado(self, mensaje):

        self.procesando = False

        self.actualizar_controles()
        self.actualizar_resumen()

        mostrar_dialogo("Error", mensaje)

    # =====================================
    # CONTROLES Y LIMPIEZA
    # =====================================

    def actualizar_controles(self):

        bloquear_recursos = (
            self.procesando
            or self.cargando
            or self.modo == "editar"
        )

        self.boton_volver.disabled = (
            self.procesando
        )

        self.buscador.disabled = bloquear_recursos

        self.boton_seleccionar.disabled = (
            bloquear_recursos
        )

        self.boton_limpiar.disabled = (
            bloquear_recursos
        )

        self.lista_recursos.disabled = (
            bloquear_recursos
        )

        self.campo_apertura.disabled = (
            self.procesando
        )

        self.campo_cierre.disabled = (
            self.procesando
        )

        for boton, texto in self.botones_dias.values():

            boton.disabled = self.procesando

    def limpiar(self):

        self.lista_recursos.clear_widgets()

        self.recursos = []
        self.ids_recursos.clear()
        self.dias_seleccionados.clear()

        self.filas_recursos.clear()
        self.checks_recursos.clear()

        self.buscador.text = ""

        self.campo_apertura.text = "09:00"
        self.campo_cierre.text = "18:00"

        self.cargando = False

        self.actualizar_dias()
        self.actualizar_resumen()

    def volver(self, *args):

        if self.procesando:
            return

        self.limpiar()
        self.preparar_creacion()

        self.manager.current = "horarios"