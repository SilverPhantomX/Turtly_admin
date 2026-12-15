from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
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
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHintText
)
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.menu import MDDropdownMenu

from kivy.metrics import dp

from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo

from services.lecturas_offline import mensaje_copia
from services.tareas import ejecutar_tarea
from services.recurso_service import obtener_recursos
from services.horario_service import obtener_horarios
from services.horario_service import (
    obtener_horarios,
    desactivar_horario,
    reactivar_horario
)
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)


# Color principal definido en views.estilos.

VERDE = (0.1, 0.6, 0.3, 1)
GRIS = (0.5, 0.5, 0.5, 1)

DIAS = {
    1: "Lunes",
    2: "Martes",
    3: "Miércoles",
    4: "Jueves",
    5: "Viernes",
    6: "Sábado",
    7: "Domingo"
}


class HorariosScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.recursos = []
        self.horarios = []

        self.recurso_actual = None
        self.id_establecimiento = None
        self.rol = None

        self.version_carga = 0
        self.menu = None
        self.cargando = False
        self.procesando_estado = False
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

        fila = MDBoxLayout(
            size_hint_y=None,
            height=dp(60)
        )

        boton_volver = MDIconButton(
            icon="arrow-left",
            theme_icon_color="Custom",
            icon_color=BLANCO,
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5}
        )

        boton_volver.bind(
            on_release=self.volver_atras
        )

        fila.add_widget(boton_volver)

        titulos = MDBoxLayout(
            orientation="vertical"
        )

        self.lbl_establecimiento = TituloEncabezado(
            text="",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        titulos.add_widget(self.lbl_establecimiento)

        titulos.add_widget(
            MDLabel(
                text="Horarios",
                halign="center",
                bold=True,
                theme_text_color="Custom",
                text_color=BLANCO
            )
        )

        fila.add_widget(titulos)

        fila.add_widget(
            MDBoxLayout(
                size_hint_x=None,
                width=dp(40)
            )
        )

        header.add_widget(fila)

        self.lbl_cantidad = MDLabel(
            text="Horarios: 0",
            halign="center",
            theme_text_color="Custom",
            text_color=BLANCO
        )

        header.add_widget(self.lbl_cantidad)

        layout.add_widget(header)

        # =====================================
        # BUSCADOR DE RECURSOS
        # =====================================

        controles = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(10),
            spacing=dp(8)
        )

        self.buscador = MDTextField(
            MDTextFieldHintText(
                text="Buscar recurso"
            ), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined",
            size_hint_y=None,
            height=dp(56),
            multiline=False
        )

        controles.add_widget(self.buscador)

        fila_botones = MDBoxLayout(
            size_hint_y=None,
            height=dp(44),
            spacing=dp(5)
        )

        self.texto_selector = MDButtonText(
            text="Seleccionar recurso"
        )

        self.boton_selector = MDButton(
            self.texto_selector,
            style="outlined",
            pos_hint={"center_y": 0.5}
        )

        self.boton_selector.bind(
            on_release=self.abrir_selector
        )

        fila_botones.add_widget(
            self.boton_selector
        )

        self.boton_crear = MDButton(
            MDButtonText(
                text="+ Nuevo"
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            pos_hint={"center_y": 0.5}
        )

        self.boton_crear.bind(
            on_release=self.nuevo_horario
        )

        fila_botones.add_widget(
            self.boton_crear
        )

        controles.add_widget(fila_botones)

        # =====================================
        # MOSTRAR INACTIVOS
        # =====================================

        fila_filtro = MDBoxLayout(
            size_hint_y=None,
            height=dp(40)
        )

        self.check_inactivos = MDCheckbox(
            size_hint=(None, None),
            size=(dp(40), dp(40))
        )

        self.check_inactivos.bind(
            active=self.cambiar_filtro
        )

        fila_filtro.add_widget(
            self.check_inactivos
        )

        fila_filtro.add_widget(
            MDLabel(
                text="Mostrar horarios inactivos"
            )
        )

        controles.add_widget(fila_filtro)

        layout.add_widget(controles)

        # =====================================
        # LISTADO SEMANAL
        # =====================================

        scroll = MDScrollView()

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=dp(10),
            spacing=dp(8)
        )

        scroll.add_widget(self.lista)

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

    # =====================================
    # PERMISOS Y NAVEGACIÓN
    # =====================================

    def puede_editar(self):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False

        return self.rol in (
            "propietario",
            "administrador"
        )

    def volver_atras(self, *args):

        self.manager.current = "gestion"

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()

        membresia = app.establecimiento_actual

        if membresia is None:
            return

        establecimiento = membresia["establecimiento"]

        nuevo_id = establecimiento[
            "id_establecimiento"
        ]

        if nuevo_id != self.id_establecimiento:

            self.recurso_actual = None

        self.id_establecimiento = nuevo_id
        self.rol = membresia["rol"]

        self.lbl_establecimiento.text = (
            establecimiento["nombre"]
        )

        self.boton_crear.disabled = (
            not self.puede_editar()
        )

        self.buscador.text = ""

        self.cargar_recursos()

    def on_leave(self, *args):

        self.version_carga += 1

        if self.menu is not None:

            self.menu.dismiss()
            self.menu = None

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == "horarios"
        )

    # =====================================
    # CARGAR RECURSOS
    # =====================================

    def cargar_recursos(self):

        app = MDApp.get_running_app()

        self.version_carga += 1

        version = self.version_carga

        id_establecimiento = self.id_establecimiento

        self.cargando = True
        self.boton_selector.disabled = True

        self.recursos = []
        self.horarios = []

        self.mostrar_mensaje(
            "Cargando recursos..."
        )

        ejecutar_tarea(
            tarea=lambda: obtener_recursos(
                app.sesion,
                id_establecimiento,
                incluir_inactivos=True
            ),
            al_completar=lambda respuesta:
                self.resultado_recursos(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_recursos(self, respuesta, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        if (
            respuesta is None
            or respuesta.status_code != 200
        ):

            self.error_carga(
                mensaje_copia(respuesta, "No se pudieron cargar los recursos."),
                version
            )
            return

        self.recursos = sorted(
            respuesta.json(),
            key=lambda r: r["nombre"].casefold()
        )

        self.boton_selector.disabled = (
            not self.recursos
        )

        if not self.recursos:

            self.recurso_actual = None

            self.texto_selector.text = (
                "Seleccionar recurso"
            )

            self.mostrar_mensaje(
                "No existen recursos registrados."
            )
            return

        id_anterior = (
            self.recurso_actual["id_recurso"]
            if self.recurso_actual
            else None
        )

        recurso = next(
            (
                r for r in self.recursos
                if r["id_recurso"] == id_anterior
            ),
            None
        )

        if recurso is None:

            recurso = next(
                (
                    r for r in self.recursos
                    if r["activo"]
                ),
                self.recursos[0]
            )

        self.seleccionar_recurso(recurso)

    # =====================================
    # SELECTOR DE RECURSOS
    # =====================================

    def abrir_selector(self, *args):
        
        if self.procesando_estado:
            return

        busqueda = (
            self.buscador.text.strip().casefold()
        )

        recursos = [
            r for r in self.recursos
            if busqueda in r["nombre"].casefold()
        ]

        if not recursos:

            mostrar_dialogo(
                "Información",
                "No se encontraron recursos."
            )
            return

        items = []

        for recurso in recursos:

            nombre = recurso["nombre"]

            if not recurso["activo"]:
                nombre += " (Inactivo)"

            items.append({
                "text": nombre,
                "on_release": lambda r=recurso:
                    self.seleccionar_recurso(r)
            })

        self.menu = MDDropdownMenu(
            caller=self.boton_selector,
            items=items,
            width_mult=4
        )

        self.menu.open()

    def seleccionar_recurso(self, recurso):

        if self.menu is not None:

            self.menu.dismiss()
            self.menu = None

        self.recurso_actual = recurso

        nombre = recurso["nombre"]

        if len(nombre) > 22:

            nombre = nombre[:19] + "..."

        self.texto_selector.text = nombre

        self.cargar_horarios()

    # =====================================
    # CARGAR HORARIOS
    # =====================================

    def cargar_horarios(self):

        if self.recurso_actual is None:
            return

        app = MDApp.get_running_app()

        self.version_carga += 1

        version = self.version_carga

        id_establecimiento = self.id_establecimiento

        id_recurso = self.recurso_actual[
            "id_recurso"
        ]

        self.cargando = True

        self.horarios = []

        self.mostrar_mensaje(
            "Cargando horarios..."
        )

        ejecutar_tarea(
            tarea=lambda: obtener_horarios(
                app.sesion,
                id_establecimiento,
                id_recurso=id_recurso,
                incluir_inactivos=True
            ),
            al_completar=lambda respuesta:
                self.resultado_horarios(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_carga(
                    mensaje,
                    version
                )
        )

    def resultado_horarios(self, respuesta, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        if (
            respuesta is None
            or respuesta.status_code != 200
        ):

            self.error_carga(
                mensaje_copia(respuesta, "No se pudieron cargar los horarios."),
                version
            )
            return

        self.horarios = respuesta.json()

        self.mostrar_horarios()

    def error_carga(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.cargando = False

        self.boton_selector.disabled = (
            not self.recursos
        )

        self.mostrar_mensaje(mensaje)

    def mostrar_mensaje(self, mensaje):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = "Horarios: 0"

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                size_hint_y=None,
                height=dp(60)
            )
        )

    # =====================================
    # FILTROS Y LISTADO SEMANAL
    # =====================================

    def cambiar_filtro(self, *args):

        if not self.cargando and self.recurso_actual:

            self.mostrar_horarios()

    def mostrar_horarios(self):

        self.lista.clear_widgets()

        horarios = [
            h for h in self.horarios
            if h["activo"]
            or self.check_inactivos.active
        ]

        self.lbl_cantidad.text = (
            f"Horarios: {len(horarios)} "
            f"de {len(self.horarios)}"
        )

        for numero, nombre in DIAS.items():

            horarios_dia = [
                h for h in horarios
                if h["dia_semana"] == numero
            ]

            horarios_dia.sort(
                key=lambda h: h["hora_apertura"]
            )

            tarjeta = self.crear_tarjeta_dia(
                nombre,
                horarios_dia
            )

            self.lista.add_widget(tarjeta)

    def crear_tarjeta_dia(self, nombre, horarios):

        altura = (
            44 + len(horarios) * 44
            if horarios
            else 76
        )

        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(altura),
            padding=dp(10),
            spacing=dp(2),
            radius=[dp(12)]
        )

        tarjeta.add_widget(
            MDLabel(
                text=nombre,
                bold=True,
                size_hint_y=None,
                height=dp(22)
            )
        )

        if not horarios:

            tarjeta.add_widget(
                MDLabel(
                    text="Sin horarios configurados",
                    theme_text_color="Custom",
                    text_color=GRIS,
                    size_hint_y=None,
                    height=dp(28)
                )
            )

            return tarjeta

        for horario in horarios:

            tarjeta.add_widget(
                self.crear_fila_horario(horario)
            )

        return tarjeta

    def crear_fila_horario(self, horario):

        fila = MDBoxLayout(
            size_hint_y=None,
            height=dp(40),
            spacing=dp(4)
        )

        apertura = horario["hora_apertura"][:5]
        cierre = horario["hora_cierre"][:5]

        activo = horario["activo"]

        texto = f"{apertura} - {cierre}"

        if not activo:

            texto += " (Inactivo)"

        fila.add_widget(
            MDLabel(
                text=texto,
                theme_text_color="Custom",
                text_color=VERDE if activo else GRIS
            )
        )

        if self.puede_editar():

            editar = MDIconButton(
                icon="pencil",
                theme_icon_color="Custom",
                icon_color=AZUL,
                size_hint=(None, None),
                size=(dp(40), dp(40))
            )

            editar.bind(
                on_release=lambda *args:
                    self.editar_horario(horario)
            )

            fila.add_widget(editar)

            estado = MDIconButton(
                icon="power" if activo else "restore",
                theme_icon_color="Custom",
                icon_color=GRIS if activo else VERDE,
                size_hint=(None, None),
                size=(dp(40), dp(40))
            )

            estado.bind(
                on_release=lambda *args:
                    self.cambiar_estado_horario(horario)
            )

            fila.add_widget(estado)

        return fila

    # =====================================
    # OPERACIONES PROVISIONALES
    # =====================================

    def nuevo_horario(self, *args):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando_estado
        ):
            return

        formulario = self.manager.get_screen(
            "formulario_horario"
        )

        formulario.preparar_creacion(
            self.recurso_actual
        )

        self.manager.current = "formulario_horario"


    def editar_horario(self, horario):

        if (
            not self.puede_editar()
            or self.cargando
            or self.procesando_estado
        ):
            return

        if not self.recurso_actual:
            return

        if not self.recurso_actual["activo"]:

            mostrar_dialogo(
                "Error",
                "El recurso está inactivo."
            )
            return

        formulario = self.manager.get_screen(
            "formulario_horario"
        )

        formulario.preparar_edicion(
            horario,
            self.recurso_actual
        )

        self.manager.current = "formulario_horario"

    def cambiar_estado_horario(self, horario):

        if (
            not self.puede_editar()
            or self.procesando_estado
            or self.cargando
        ):
            return

        if self.recurso_actual is None:
            return

        if not self.recurso_actual["activo"]:

            mostrar_dialogo(
                "Error",
                "El recurso está inactivo."
            )
            return

        accion = (
            "Desactivar"
            if horario["activo"]
            else "Reactivar"
        )

        dia = DIAS[horario["dia_semana"]]

        apertura = horario["hora_apertura"][:5]
        cierre = horario["hora_cierre"][:5]

        cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        confirmar = MDButton(
            MDButtonText(text=accion),
            style="text"
        )

        cancelar.bind(
            on_release=lambda *args:
                self.dialogo.dismiss()
        )

        confirmar.bind(
            on_release=lambda *args:
                self.confirmar_cambio_estado(horario)
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text=f"{accion} horario"
            ),
            MDDialogSupportingText(
                text=(
                    f"Recurso: {self.recurso_actual['nombre']}\n"
                    f"Día: {dia}\n"
                    f"Horario: {apertura} - {cierre}\n\n"
                    f"¿Deseas {accion.lower()} este horario?"
                )
            ),
            MDDialogButtonContainer(
                cancelar,
                confirmar
            )
        )

        self.dialogo.open()
        
    def confirmar_cambio_estado(self, horario):

        if (
            self.procesando_estado
            or self.cargando
            or not self.puede_editar()
        ):
            return

        self.dialogo.dismiss()

        self.procesando_estado = True
        self.boton_selector.disabled = True
        self.boton_crear.disabled = True

        app = MDApp.get_running_app()

        id_establecimiento = self.id_establecimiento
        id_horario = horario["id_horario"]

        version = self.version_carga

        funcion = (
            desactivar_horario
            if horario["activo"]
            else reactivar_horario
        )

        ejecutar_tarea(
            tarea=lambda: funcion(
                app.sesion,
                id_establecimiento,
                id_horario
            ),
            al_completar=lambda respuesta:
                self.resultado_cambio_estado(
                    respuesta,
                    version
                ),
            al_error=lambda mensaje:
                self.error_cambio_estado(
                    mensaje,
                    version
                )
        )


    def resultado_cambio_estado(self, respuesta, version):

        self.procesando_estado = False

        if not self.carga_vigente(version):
            return

        self.restaurar_controles()

        if respuesta is None:

            mostrar_dialogo(
                "Error",
                "No existe una sesión activa."
            )
            return

        if respuesta.status_code in (200, 204):

            self.cargar_horarios()

            mostrar_dialogo(
                "Operación exitosa",
                "El estado del horario se actualizó correctamente."
            )
            return

        mensajes = {
            401: "La sesión no es válida.",
            403: "No tienes permisos.",
            404: "No se encontró el horario.",
            409: "Existe un conflicto que impide cambiar el estado.",
            422: "La solicitud no es válida.",
            429: "Demasiadas solicitudes."
        }

        mensaje = mensajes.get(
            respuesta.status_code,
            "No se pudo actualizar el horario."
        )

        try:

            detalle = respuesta.json().get("detail")

            if isinstance(detalle, str):
                mensaje = detalle

        except ValueError:
            pass


        mostrar_dialogo("Error", mensaje)


    def error_cambio_estado(self, mensaje, version):

        self.procesando_estado = False

        if not self.carga_vigente(version):
            return

        self.restaurar_controles()

        mostrar_dialogo("Error", mensaje)


    def restaurar_controles(self):

        self.boton_selector.disabled = (
            not self.recursos
        )

        self.boton_crear.disabled = (
            not self.puede_editar()
        )
