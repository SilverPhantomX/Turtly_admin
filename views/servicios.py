from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from views.header import TituloEncabezado
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText
from kivymd.uix.fitimage import FitImage
from kivymd.uix.button import MDButton, MDButtonText, MDIconButton
from kivy.metrics import dp
from kivy.clock import Clock


from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo

from services.lecturas_offline import mensaje_copia
from services.tareas import ejecutar_tarea
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer
)
from decimal import Decimal
from services.servicio_service import (
    obtener_servicios,
    desactivar_servicio,
    reactivar_servicio
)

# Color principal definido en views.estilos.

class ServiciosScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.servicios = []
        self.rol = None
        self.id_establecimiento = None
        self.version_carga = 0
        
        self.filtro_estado = "todos"
        self.botones_filtro = {}
        self.procesando_estado = False
        self.dialogo = None
        
        self.tarjetas_servicios = {}
        self.evento_busqueda = None
        

        # Color principal definido en views.estilos.
        BLANCO = (1, 1, 1, 1)

        layout = MDBoxLayout(
            orientation="vertical",
            md_bg_color=FONDO
        )

        # =========================
        # ENCABEZADO COMPACTO
        # =========================
        encabezado = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(90),
            padding=[dp(8), dp(6), dp(8), dp(8)],
            spacing=dp(2),
            md_bg_color=AZUL
        )

        fila_superior = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40)
        )


        # Botón volver: solo flecha blanca
        self.boton_volver = MDIconButton(
            icon="arrow-left",
            theme_icon_color="Custom",
            icon_color=(1, 1, 1, 1),
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5}
        )
        self.boton_volver.bind(on_release=self.volver_atras)

        # Bloque central de títulos
        bloque_titulos = MDBoxLayout(
            orientation="vertical",
            size_hint_x=1,
            spacing=dp(0)
        )
        self.lbl_establecimiento = TituloEncabezado(
            text="",
            halign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            bold=True
        )

        self.lbl_titulo = MDLabel(
            text="Servicios",
            halign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            bold=True
        )

        bloque_titulos.add_widget(self.lbl_establecimiento)
        bloque_titulos.add_widget(self.lbl_titulo)
        espaciador_derecha = MDBoxLayout(
            size_hint=(None, None),
            size=(dp(40), dp(40))
        )

        fila_superior.add_widget(self.boton_volver)
        fila_superior.add_widget(bloque_titulos)
        fila_superior.add_widget(espaciador_derecha)

        self.lbl_cantidad = MDLabel(
            text="Servicios: 0",
            halign="center",
            adaptive_height=True,
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1)
        )

        encabezado.add_widget(fila_superior)
        encabezado.add_widget(self.lbl_cantidad)

        layout.add_widget(encabezado)

        # =========================
        # CONTROLES SUPERIORES
        # =========================
        controles = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(72),
            padding=[dp(12), dp(10), dp(12), dp(10)],
            spacing=dp(10)
        )

        self.buscador = MDTextField(
            MDTextFieldHintText(text="Buscar Servicio"), theme_line_color="Custom", line_color_normal=BORDE, line_color_focus=AZUL,
            mode="outlined"
        )
        self.buscador.bind(text=self.programar_busqueda)

        self.boton_crear = MDButton(
            MDButtonText(text="+ Nuevo Servicio"),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color=AZUL,
            size_hint_x=None,
            width=dp(150)
        )
        self.boton_crear.bind(on_release=self.nuevo_servicio)

        controles.add_widget(self.buscador)
        controles.add_widget(self.boton_crear)

        layout.add_widget(controles)
        # Filtros de estado
        filtros = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(44),
            padding=[dp(10), 0, dp(10), 0],
            spacing=dp(5)
        )

        opciones = [
            ("Todos", "todos"),
            ("Activos", "activos"),
            ("Inactivos", "inactivos")
        ]

        for titulo, estado in opciones:

            seleccionado = estado == "todos"

            texto = MDButtonText(
                text=titulo,
                theme_text_color="Custom",
                text_color=BLANCO if seleccionado else AZUL
            )

            boton = MDButton(
                texto,
                style="filled",
                theme_bg_color="Custom",
                md_bg_color=AZUL if seleccionado else BLANCO,
                theme_line_color="Custom",
                line_color=AZUL,
                pos_hint={"center_y": 0.5}
            )

            boton.bind(
                on_release=lambda *args, e=estado:
                    self.cambiar_filtro(e)
            )

            self.botones_filtro[estado] = (boton, texto)

            filtros.add_widget(boton)

        layout.add_widget(filtros)

        # =========================
        # LISTADO
        # =========================
        scroll = MDScrollView()

        self.lista = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=[dp(10), dp(0), dp(10), dp(10)],
            spacing=dp(10)
        )

        scroll.add_widget(self.lista)
        layout.add_widget(scroll)

        # =========================
        # FOOTER
        # =========================
        layout.add_widget(
            BarraNavegacion(pantalla_actual="gestion")
        )

        self.add_widget(layout)

    def on_pre_enter(self, *args):

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual

        if membresia is None:
            return

        establecimiento = membresia["establecimiento"]

        self.id_establecimiento = establecimiento["id_establecimiento"]
        self.rol = membresia["rol"]

        self.lbl_establecimiento.text = establecimiento["nombre"]
        self.boton_crear.disabled = not self.puede_editar()

        self.servicios = []
        self.buscador.text = ""

        self.cargar_servicios()

    def on_leave(self, *args):

        self.version_carga += 1
    
        if self.evento_busqueda is not None:
        
            self.evento_busqueda.cancel()
    
            self.evento_busqueda = None

    def puede_editar(self):
        if getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)():
            return False

        return self.rol in [
            "propietario",
            "administrador"
        ]

    def cargar_servicios(self):

        app = MDApp.get_running_app()

        self.version_carga += 1
        version = self.version_carga
        id_establecimiento = self.id_establecimiento

        self.servicios = []
        self.lista.clear_widgets()
        self.lbl_cantidad.text = "Cargando..."

        self.mostrar_mensaje(
            "Cargando Servicios..."
        )

        ejecutar_tarea(
            tarea=lambda: obtener_servicios(
                app.sesion,
                id_establecimiento,
                incluir_inactivos=True
            ),
            al_completar=lambda respuesta:
                self.resultado_servicios(respuesta, version),
            al_error=lambda mensaje:
                self.error_servicios(mensaje, version)
        )

    def carga_vigente(self, version):

        return (
            version == self.version_carga
            and self.manager.current == self.name
        )

    def resultado_servicios(self, respuesta, version):

        if not self.carga_vigente(version):
            return

        self.lista.clear_widgets()

        if respuesta is None or respuesta.status_code != 200:

            self.error_servicios(
                mensaje_copia(respuesta, "No se pudieron obtener los Servicios."),
                version
            )
            return

        self.servicios = respuesta.json()

        self.tarjetas_servicios.clear()

        self.filtrar_servicios()

    def filtrar_servicios(self, *args):

        busqueda = self.buscador.text.strip().casefold()

        filtrados = []

        for servicio in self.servicios:

            activo = servicio["activo"]

            if self.filtro_estado == "activos" and not activo:
                continue

            if self.filtro_estado == "inactivos" and activo:
                continue

            nombre = servicio["nombre"].casefold()

            descripcion = (
                servicio.get("descripcion") or ""
            ).casefold()

            if busqueda in nombre or busqueda in descripcion:

                filtrados.append(servicio)

        self.mostrar_servicios(filtrados)

    def mostrar_servicios(self, Servicios):

        self.lista.clear_widgets()

        self.lbl_cantidad.text = (
            f"Servicios: {len(Servicios)} de {len(self.servicios)}"
        )

        if not Servicios:

            self.mostrar_mensaje(
                "No se encontraron Servicios."
            )
            return

        for Servicio in Servicios:

            id_servicio = Servicio["id_servicio"]

            if id_servicio not in self.tarjetas_servicios:

                self.tarjetas_servicios[id_servicio] = (
                    self.crear_tarjeta(Servicio)
                )

            tarjeta = self.tarjetas_servicios[id_servicio]

            self.lista.add_widget(tarjeta)

    def crear_tarjeta(self, servicio):

        tarjeta = MDCard(theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", 
            orientation="vertical",
            size_hint_y=None,
            height=dp(175 if self.puede_editar() else 135),
            padding=dp(12),
            spacing=dp(4),
            radius=[dp(12)],
            md_bg_color=AZUL_SUAVE
        )

        tarjeta.add_widget(
            MDLabel(
                text=servicio["nombre"],
                bold=True
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=(
                    f"Duración: "
                    f"{servicio['duracion_minutos']} minutos"
                )
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=f"Precio: {self.formatear_precio(servicio)}"
            )
        )

        tarjeta.add_widget(
            MDLabel(
                text=servicio.get("descripcion")
                or "Sin descripción"
            )
        )

        activo = servicio["activo"]

        tarjeta.add_widget(
            MDLabel(
                text="Activo" if activo else "Inactivo",
                theme_text_color="Custom",
                text_color=(
                    (0.1, 0.6, 0.3, 1)
                    if activo
                    else (0.6, 0.6, 0.6, 1)
                )
            )
        )

        if self.puede_editar():

            acciones = MDBoxLayout(
                size_hint_y=None,
                height=dp(48),
                spacing=dp(10)
            )

            boton_editar = MDButton(
                MDButtonText(text="Editar"),
                style="text", theme_width="Custom", theme_height="Custom",
                size_hint=(1, None), height=dp(48),
            )

            boton_editar.bind(
                on_release=lambda *args, s=servicio:
                    self.editar_servicio(s)
            )

            acciones.add_widget(boton_editar)

            boton_estado = MDButton(
                MDButtonText(
                    text="Desactivar" if activo else "Reactivar"
                ),
                style="text", theme_width="Custom", theme_height="Custom",
                size_hint=(1, None), height=dp(48),
            )

            boton_estado.bind(
                on_release=lambda *args, s=servicio:
                    self.cambiar_estado_servicio(s)
            )

            acciones.add_widget(boton_estado)

            tarjeta.add_widget(acciones)

        return tarjeta

    def nuevo_servicio(self, *args):
        if not self.puede_editar():
            return
        formulario = self.manager.get_screen('formulario_servicio')
        formulario.preparar_creacion()
        self.manager.current = 'formulario_servicio'

    def editar_servicio(self, servicio):
        if not self.puede_editar():
            return
        formulario = self.manager.get_screen('formulario_servicio')
        formulario.preparar_edicion(servicio)
        self.manager.current = 'formulario_servicio'
        
    def cambiar_estado_servicio(self, servicio):

        if not self.puede_editar():
            return

        mostrar_dialogo(
            "Cambiar estado",
            "Esta funcionalidad está en desarrollo."
        )

    def cambiar_estado_servicio(self, servicio):

        if not self.puede_editar():
            return

        if self.procesando_estado:
            return

        accion = (
            "Desactivar"
            if servicio["activo"]
            else "Reactivar"
        )

        boton_cancelar = MDButton(
            MDButtonText(text="Cancelar"),
            style="text"
        )

        boton_confirmar = MDButton(
            MDButtonText(text=accion),
            style="text"
        )

        boton_cancelar.bind(
            on_release=lambda *args:
                self.dialogo.dismiss()
        )

        boton_confirmar.bind(
            on_release=lambda *args:
                self.confirmar_cambio_estado(servicio)
        )

        self.dialogo = MDDialog(
            MDDialogHeadlineText(
                text=f"{accion} servicio"
            ),
            MDDialogSupportingText(
                text=(
                    f"¿Estás seguro de que deseas "
                    f"{accion.lower()} el servicio "
                    f"{servicio['nombre']}?"
                )
            ),
            MDDialogButtonContainer(
                boton_cancelar,
                boton_confirmar
            )
        )

        self.dialogo.open()

    def mostrar_mensaje(self, mensaje):

        self.lista.add_widget(
            MDLabel(
                text=mensaje,
                halign="center",
                adaptive_height=True
            )
        )

    def error_servicios(self, mensaje, version):

        if not self.carga_vigente(version):
            return

        self.lista.clear_widgets()
        self.lbl_cantidad.text = "Error de carga"
        self.mostrar_mensaje(mensaje)

    def volver_atras(self, *args):
        self.manager.current = "gestion"
        
    def cambiar_filtro(self, estado):

        if self.filtro_estado == estado:
            return
    
        self.filtro_estado = estado
    
        for clave, (boton, texto) in self.botones_filtro.items():
        
            seleccionado = clave == estado
    
            boton.md_bg_color = (
                AZUL if seleccionado else BLANCO
            )
    
            texto.text_color = (
                BLANCO if seleccionado else AZUL
            )
    
        self.filtrar_servicios()
            
    def programar_busqueda(self, *args):

        if self.evento_busqueda is not None:
            self.evento_busqueda.cancel()

        self.evento_busqueda = Clock.schedule_once(
            self.ejecutar_busqueda,
            0.25
        )


    def ejecutar_busqueda(self, dt):

        self.evento_busqueda = None

        self.filtrar_servicios()
        
    def formatear_precio(self, servicio):

        precio = Decimal(str(servicio["precio"]))
        moneda = servicio["moneda"]

        if precio == 0:
            return "Gratis"

        if moneda == "CLP" and precio == precio.to_integral_value():

            formato = f"{precio:,.0f}".replace(",", ".")

            return f"${formato} CLP"

        return f"{precio:.2f} {moneda}"
    
    def confirmar_cambio_estado(self, servicio):

        if self.procesando_estado or not self.puede_editar():
            return
    
        if self.dialogo:
            self.dialogo.dismiss()
    
        self.procesando_estado = True
    
        app = MDApp.get_running_app()
    
        id_establecimiento = self.id_establecimiento
        id_servicio = servicio["id_servicio"]
        version = self.version_carga
    
        if servicio["activo"]:
        
            funcion = desactivar_servicio
    
        else:
        
            funcion = reactivar_servicio
    
        ejecutar_tarea(
            tarea=lambda: funcion(
                app.sesion,
                id_establecimiento,
                id_servicio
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
    
        if respuesta is None:
        
            mostrar_dialogo(
                "Error",
                "No existe una sesión activa."
            )
            return
    
        if respuesta.status_code == 200:
        
            servicio = respuesta.json()
    
            mensaje = (
                "El servicio se reactivó correctamente."
                if servicio["activo"]
                else "El servicio se desactivó correctamente."
            )
    
            self.cargar_servicios()
    
            mostrar_dialogo(
                "Operación exitosa",
                mensaje
            )
    
            return
    
        mensajes = {
            401: "La sesión no es válida.",
            403: "No tienes permisos.",
            404: "No se encontró el servicio.",
            409: "Existe un conflicto que impide cambiar el estado.",
            422: "La solicitud no es válida.",
            429: "Demasiadas solicitudes."
        }
    
        mensaje = mensajes.get(
            respuesta.status_code,
            "No se pudo cambiar el estado del servicio."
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
    
        if self.carga_vigente(version):
        
            mostrar_dialogo("Error", mensaje)
