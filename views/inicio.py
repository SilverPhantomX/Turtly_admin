from views.estilos import AZUL, BLANCO, FONDO, AZUL_SUAVE, BORDE, LOGO_BLANCO
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.button import MDButton, MDButtonText
from kivy.metrics import dp

from views.header import Header, BLANCO
from views.barra_navegacion import BarraNavegacion
from views.componentes import mostrar_dialogo
from services.tareas import ejecutar_tarea
from services.reserva_service import obtener_resumen_reservas


class InicioScreen(MDScreen):
    CAMPOS = {
        'Total': 'total', 'Próximas': 'proximas', 'Pendientes': 'pendientes',
        'Confirmadas': 'confirmadas', 'Finalizadas': 'finalizadas',
        'Canceladas': 'canceladas', 'Rechazadas': 'rechazadas',
        'Expiradas': 'expiradas', 'No asistieron': 'no_asistio',
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._consulta = 0
        layout = MDBoxLayout(orientation='vertical', md_bg_color=FONDO)
        layout.add_widget(Header('Turtly Admin'))
        scroll = MDScrollView()
        contenido = MDBoxLayout(orientation='vertical', adaptive_height=True,
                                padding=dp(20), spacing=dp(15))
        self.lbl_nombre = MDLabel(text='', bold=True, adaptive_height=True)
        self.lbl_rol = MDLabel(text='', adaptive_height=True)
        self.lbl_estado = MDLabel(text='', adaptive_height=True)
        for etiqueta in (self.lbl_nombre, self.lbl_rol, self.lbl_estado):
            contenido.add_widget(etiqueta)
        boton_cambiar = MDButton(MDButtonText(text='Cambiar establecimiento'), style='outlined')
        boton_cambiar.bind(on_release=self.volver)
        contenido.add_widget(boton_cambiar)
        contenido.add_widget(MDLabel(text='Resumen de reservas', bold=True, adaptive_height=True))
        resumen = MDGridLayout(cols=2, adaptive_height=True, spacing=dp(10))
        self.indicadores = {}
        for estado in self.CAMPOS:
            resumen.add_widget(self.crear_indicador(estado))
        contenido.add_widget(resumen)
        contenido.add_widget(MDLabel(text='Accesos rápidos', bold=True, adaptive_height=True))
        accesos = MDGridLayout(cols=2, adaptive_height=True, spacing=dp(10))
        for titulo, pantalla in (
            ('Reservas', 'reservas'),
            ('Calendario', 'calendario'),
            ('Verificar acceso', 'verificar_acceso'),
            ('Gestión', 'gestion'),
        ):
            accesos.add_widget(self.crear_acceso(titulo, pantalla))
        contenido.add_widget(accesos)
        scroll.add_widget(contenido)
        layout.add_widget(scroll)
        layout.add_widget(BarraNavegacion(pantalla_actual='inicio'))
        self.add_widget(layout)

    def crear_indicador(self, estado):
        tarjeta = MDCard(theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", orientation='vertical', size_hint_y=None, height=dp(100),
                         padding=dp(10), radius=[dp(12)], md_bg_color=AZUL_SUAVE)
        cantidad = MDLabel(text='--', bold=True, halign='center', font_style='Headline')
        self.indicadores[estado] = cantidad
        tarjeta.add_widget(cantidad)
        tarjeta.add_widget(MDLabel(text=estado, halign='center'))
        return tarjeta

    def crear_acceso(self, titulo, pantalla):
        tarjeta = MDCard(md_bg_color=BLANCO, theme_bg_color="Custom", line_color=BORDE, theme_line_color="Custom", orientation='vertical', size_hint_y=None, height=dp(70),
                         padding=dp(5), radius=[dp(12)])
        boton = MDButton(MDButtonText(text=titulo), style='text', pos_hint={'center_x': 0.5})
        boton.bind(on_release=lambda *args: self.navegar(pantalla))
        tarjeta.add_widget(boton)
        return tarjeta

    def on_pre_enter(self, *args):
        membresia = MDApp.get_running_app().establecimiento_actual
        if membresia is None:
            return
        establecimiento = membresia['establecimiento']
        self.lbl_nombre.text = establecimiento['nombre']
        self.lbl_rol.text = f"Rol: {membresia['rol'].capitalize()}"
        self.lbl_estado.text = 'Estado: Publicado' if establecimiento['publicado'] else 'Estado: No publicado'
        self.cargar_resumen()

    def cargar_resumen(self):
        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        if membresia is None:
            return
        id_est = membresia['establecimiento']['id_establecimiento']
        self._consulta += 1
        consulta = self._consulta
        for indicador in self.indicadores.values():
            indicador.text = '--'
        ejecutar_tarea(
            tarea=lambda: obtener_resumen_reservas(app.sesion, id_est),
            al_completar=lambda respuesta: self.resultado_resumen(respuesta, id_est, consulta),
            al_error=lambda mensaje: self.error_resumen(mensaje, id_est, consulta),
        )

    def establecimiento_coincide(self, id_est, consulta):
        membresia = MDApp.get_running_app().establecimiento_actual
        return (membresia is not None and self.manager is not None
                and self.manager.current == self.name and self._consulta == consulta
                and membresia['establecimiento']['id_establecimiento'] == id_est)

    def resultado_resumen(self, respuesta, id_est, consulta):
        if not self.establecimiento_coincide(id_est, consulta):
            return
        if respuesta is None or respuesta.status_code != 200:
            self.error_resumen('No se pudo obtener el resumen de reservas.', id_est, consulta)
            return
        try:
            datos = respuesta.json()
            for titulo, campo in self.CAMPOS.items():
                self.indicadores[titulo].text = str(datos.get(campo, '--'))
        except (ValueError, AttributeError):
            self.error_resumen('Respuesta del servidor no válida.', id_est, consulta)

    def error_resumen(self, mensaje, id_est, consulta):
        if self.establecimiento_coincide(id_est, consulta):
            mostrar_dialogo('Error', mensaje)

    def navegar(self, pantalla):
        if self.manager.has_screen(pantalla):
            self.manager.current = pantalla
        else:
            mostrar_dialogo('Turtly Admin', 'Esta funcionalidad está en desarrollo.')

    def volver(self, *args):
        MDApp.get_running_app().establecimiento_actual = None
        self.manager.current = 'mis_establecimientos'
