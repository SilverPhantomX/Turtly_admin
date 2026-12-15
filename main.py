import os
from pathlib import Path

os.environ["KIVY_NO_FILELOG"] = "1"

from kivymd.app import MDApp
from views.compatibilidad_android import configurar_graficos
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.dialog import MDDialog
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.pickers import MDModalDatePicker, MDModalInputDatePicker
from views.componentes import logo, mostrar_dialogo
from views.estilos import AZUL, FONDO, LOGO
from kivy.utils import platform
from kivy.core.window import Window
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivy.uix.screenmanager import NoTransition
from kivy.clock import Clock
from kivy.properties import NumericProperty
from views.crear_establecimiento import CrearEstablecimientoScreen
from views.inicio import InicioScreen
from views.detalle_reserva import DetalleReservaScreen
from views.diagnostico import DiagnosticoScreen
from views.reservas import ReservasScreen
from views.calendario import CalendarioScreen
from views.verificar_codigo import VerificarCodigoScreen
from views.gestion import GestionScreen
from views.personal import PersonalScreen
from views.notificaciones import NotificacionesScreen
from views.avisos_app import AvisosApp
from services.analytics_service import AnaliticaLocal
from services.diagnostico_service import Diagnostico
from services.logging_seguro import cerrar_logging, configurar_logging
from services.persistencia_local import PreferenciasLocales
from services.remote_config import ConfiguracionRemota
from services.sesion_offline import SesionOffline
from services.control_conexion import ControlConexion
from views.panel_offline import PanelOffline
from services.tareas import ejecutar_tarea
from views.perfil import PerfilScreen
from views.login import LoginScreen
from views.area_android import preparar_area_android
from views.registro import RegistroScreen
from views.mis_establecimientos import MisEstablecimientosScreen
from views.recursos import RecursosScreen
from views.formulario_recurso import FormularioRecursoScreen
from views.servicios import ServiciosScreen
from views.formulario_servicio import FormularioServicioScreen
from views.asociaciones import AsociacionesScreen
from views.formulario_asociacion import FormularioAsociacionScreen
from views.horarios import HorariosScreen
from views.formulario_horario import FormularioHorarioScreen
from views.bloqueos import BloqueosScreen
from views.formulario_bloqueo import FormularioBloqueoScreen
from views.editar_establecimiento import EditarEstablecimientoScreen
from views.configuracion import ConfiguracionScreen
from views.imagenes import ImagenesScreen
from views.formulario_imagen import FormularioImagenScreen
from views.publicacion import PublicacionScreen
from views.establecimientos_inactivos import EstablecimientosInactivosScreen



if platform in ("win", "linux", "macosx"):
    Window.size = (400, 600)


class TurtlyAdminApp(MDApp):
    notificaciones_sin_leer = NumericProperty(0)

    def build(self):

        configurar_logging(self.user_data_dir)
        configurar_graficos()
        self.title = "Turtly Admin"

        self.icon = LOGO
        self.theme_cls.theme_style = "Light"
        self.theme_cls.primary_palette = "Lightseagreen"
        Window.clearcolor = FONDO

        # Servicio de sesión
        self.sesion = SesionOffline(self.user_data_dir, admin=True)
        self.conexion = ControlConexion(self)
        self.cerrando_sesion = False
        self.analitica = AnaliticaLocal(self.user_data_dir, "admin")
        self.diagnostico = Diagnostico(self.user_data_dir, self.analitica)
        self.configuracion_remota = ConfiguracionRemota(
            self.user_data_dir, Path(__file__).with_name("data") / "remote_config.json", "admin",
        )
        self.preferencias = PreferenciasLocales(
            self.user_data_dir, {"solo_proximas": (False, True), "proximas_minimizadas": (False, True)},
        )

        # Establecimiento seleccionado
        self.establecimiento_actual = None
        self.avisos = AvisosApp(self)

        # Administrador de pantallas
        sm = MDScreenManager( transition=NoTransition())
        sm.add_widget(InicioScreen(name="inicio"))
        sm.add_widget(ReservasScreen(name="reservas"))
        sm.add_widget(CalendarioScreen(name="calendario"))
        sm.add_widget(DetalleReservaScreen(name="detalle_reserva"))
        sm.add_widget(VerificarCodigoScreen(name="verificar_codigo"))

        # Pantalla de carga
        carga = MDScreen(name="carga")
        
        sm.add_widget(GestionScreen(name="gestion"))
        sm.add_widget(PersonalScreen(name="personal"))
        sm.add_widget(NotificacionesScreen(name="notificaciones"))

        columna = MDBoxLayout(orientation="vertical", adaptive_height=True,
                              pos_hint={"center_y": 0.5})
        columna.add_widget(logo(120))
        columna.add_widget(MDLabel(text="Cargando Turtly Admin...", halign="center",
                                    adaptive_height=True, theme_text_color="Custom", text_color=AZUL))
        carga.add_widget(columna)

        sm.add_widget(carga)

        # Autenticación
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(RegistroScreen(name="registro"))

        # Establecimientos
        sm.add_widget(MisEstablecimientosScreen(name="mis_establecimientos"))
        sm.add_widget(CrearEstablecimientoScreen(name="crear_establecimiento"))
        
        sm.add_widget(PerfilScreen(name="perfil"))
        sm.add_widget(DiagnosticoScreen(name="diagnostico"))
        sm.add_widget(RecursosScreen(name="recursos"))
        sm.add_widget(FormularioRecursoScreen(name="formulario_recurso"))
        sm.add_widget(ServiciosScreen(name="servicios"))
        sm.add_widget(FormularioServicioScreen(name='formulario_servicio'))
        sm.add_widget( AsociacionesScreen(name="asociaciones"))
        sm.add_widget(FormularioAsociacionScreen(name="formulario_asociacion"))
        sm.add_widget(HorariosScreen(name="horarios"))
        sm.add_widget(FormularioHorarioScreen(name="formulario_horario"))
        sm.add_widget(BloqueosScreen(name="bloqueos"))
        sm.add_widget(FormularioBloqueoScreen(name="formulario_bloqueo"))
        sm.add_widget(EditarEstablecimientoScreen(name="editar_establecimiento"))
        sm.add_widget(ConfiguracionScreen(name="configuracion"))
        sm.add_widget(ImagenesScreen(name="imagenes"))
        sm.add_widget(FormularioImagenScreen(name="formulario_imagen"))
        sm.add_widget(PublicacionScreen(name="publicacion"))
        sm.add_widget(EstablecimientosInactivosScreen(name="establecimientos_inactivos"))
        sm.add_widget(PanelOffline(name="offline"))

        sm.current = "carga"
        sm.bind(current=self.avisos.cambiar_pantalla)

        return sm

    def on_start(self):

        self.area_android = preparar_area_android(self.root)
        self.analitica.iniciar_sesion()
        inicio = self.root.get_screen("inicio")
        self.sondeo_configuracion = Clock.schedule_interval(inicio.actualizar_configuracion, 0.5)
        if platform == "android":
            Window.bind(on_keyboard=self.volver_android)
        self.avisos.reanudar()
        self.sondeo_offline = Clock.schedule_interval(lambda _: self.revisar_conexion(), 30)
        Clock.schedule_once(
            self.restaurar_sesion, 0.5
        )

    def on_pause(self):
        self.avisos.pausar()
        return True

    def on_resume(self):
        self.avisos.reanudar()
        self.revisar_conexion(forzar=True)

    def on_stop(self):
        detener = getattr(self.sesion, "detener", None)
        if detener is not None:
            detener()
        if self.area_android is not None:
            self.area_android.cancel()
        self.avisos.pausar()
        self.sondeo_configuracion.cancel()
        self.sondeo_offline.cancel()
        self.analitica.cerrar()
        cerrar_logging()
        if platform == "android":
            Window.unbind(on_keyboard=self.volver_android)

    def volver_android(self, _ventana, tecla, *_):
        if tecla != 27:
            return False
        if Window.keyboard_height > 0:
            Window.release_all_keyboards()
            return True
        for superior in Window.children:
            if isinstance(superior, (MDModalDatePicker, MDModalInputDatePicker)):
                superior.dispatch("on_cancel")
                return True
            if isinstance(superior, (MDDialog, MDDropdownMenu)):
                superior.dismiss()
                return True
        pantalla = self.root.current_screen
        volver = getattr(pantalla, "volver", None) or getattr(pantalla, "volver_atras", None)
        if volver is not None:
            volver()
            return True
        destinos = {"registro": "login", "reservas": "inicio", "gestion": "inicio", "perfil": "inicio"}
        if pantalla.name in destinos:
            self.root.current = destinos[pantalla.name]
            return True
        return False

    def abrir_notificaciones(self):
        if not self.cerrando_sesion and self.sesion.esta_activa() and self.root.current != "notificaciones":
            pantalla = self.root.get_screen("notificaciones")
            pantalla.origen = self.root.current
            self.root.current = pantalla.name

    def confirmar_cierre(self, iniciar, terminar):
        def cerrar():
            if self.cerrando_sesion:
                return
            self.cerrando_sesion = True
            self.avisos.reiniciar(None)
            iniciar()

            def completar(errores):
                self.cerrando_sesion = False
                terminar(not errores)
                if errores:
                    mostrar_dialogo("No se pudo cerrar sesión", "\n".join(errores))
                    return
                self.establecimiento_actual = None
                self.avisos.reiniciar(None)
                self.root.current = "login"

            ejecutar_tarea(self.sesion.cerrar, completar, lambda mensaje: completar([mensaje]))

        mostrar_dialogo("Cerrar sesión", "¿Quieres cerrar sesión en Turtly Admin?", [
            ("Volver", None), ("Cerrar sesión", cerrar),
        ])

    def sondear_notificaciones(self):
        self.avisos.sondear()

    def restaurar_sesion(self, dt):

        ejecutar_tarea(
            tarea=getattr(self.sesion, "restaurar_y_validar", self.sesion.restaurar),
            al_completar=self.resultado_restauracion,
            al_error=self.error_restauracion
        )

    def resultado_restauracion(self, errores):
        if getattr(self.sesion, "acceso_local", lambda: False)():
            self.analitica.registrar("modo_offline_activado")
            self.root.current = "offline"
        elif errores:
            self.root.current = "login"
        else:
            self.root.current = "mis_establecimientos"

    def revisar_conexion(self, forzar=False):
        self.conexion.revisar(forzar)

    def estado_conexion(self, estaba_offline, cambios, expirada, forzar):
        if getattr(self.sesion, "acceso_local", lambda: False)():
            if not estaba_offline:
                self.analitica.registrar("modo_offline_activado")
            if self.root.current == "calendario" and getattr(self.root.current_screen, "copia_offline", None):
                return
            if self.root.current != "offline":
                self.root.current = "offline"
            elif forzar:
                self.root.current_screen.actualizar()
        elif expirada:
            self.establecimiento_actual = None
            self.root.current = "login"
        elif estaba_offline:
            self.abrir_con_permisos_actuales()

    def abrir_con_permisos_actuales(self):
        guardado = getattr(self.sesion, "establecimiento_guardado", lambda: None)()
        membresias = getattr(self.sesion, "membresias_restauradas", [])
        self.establecimiento_actual = next(
            (m for m in membresias if guardado is not None and m.get("activo", True)
             and m.get("establecimiento", {}).get("activo", True)
             and m.get("establecimiento", {}).get("id_establecimiento") == guardado),
            None,
        )
        self.root.current = "inicio" if self.establecimiento_actual else "mis_establecimientos"

    def error_restauracion(self, mensaje):

        self.root.current = "login"


if __name__ == "__main__":
    TurtlyAdminApp().run()
