from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfoNotFoundError

from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.pickers import MDModalDatePicker
from kivymd.uix.screen import MDScreen
from requests.exceptions import HTTPError, RequestException

from services.calendario_service import obtener_jornada
from services.jornada_calendario import EjeJornada
from services.reserva_service import puede_administrar_reservas
from services.tareas import ejecutar_tarea
from views.barra_navegacion import BarraNavegacion
from views.componentes import boton_contorno, boton_enlace, tarjeta
from views.estilos import AZUL, AZUL_SUAVE, BLANCO, FONDO, GRIS_SUAVE
from views.header import Header
from views.orientacion_calendario import crear_control_orientacion
from views.panel_calendario import PanelCalendario


class CalendarioScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.version_carga = 0
        self.cargando = False
        self.datos_jornada = None
        self.id_recurso = None
        self.id_servicio = None
        self.dia = None
        self.ambito = None
        self.menu = None
        self.selector_fecha = None
        self.panel = None
        self.posicion_guardada = None
        self.ancho_ampliado = False
        self.cambiar_orientacion = crear_control_orientacion()

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        self.header = Header()
        volver = MDIconButton(
            icon="arrow-left", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.volver,
        )
        self.header.add_widget(volver, index=len(self.header.children))
        self.actualizar = MDIconButton(
            icon="refresh", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.recargar,
        )
        self.header.add_widget(self.actualizar)
        layout.add_widget(self.header)

        contenido = MDBoxLayout(orientation="vertical", padding=(dp(8), dp(4), dp(8), dp(4)), spacing=dp(4))
        fechas = MDBoxLayout(adaptive_height=True, spacing=dp(2))
        self.anterior = MDIconButton(icon="chevron-left", on_release=lambda *_: self.cambiar_dia(-1))
        self.siguiente = MDIconButton(icon="chevron-right", on_release=lambda *_: self.cambiar_dia(1))
        self.boton_fecha = boton_contorno("Fecha", AZUL, self.abrir_selector_fecha)
        self.fecha = self.boton_fecha.children[0]
        self.hoy = boton_enlace("Hoy", lambda *_: self.ir_a_fecha(None))
        for control in (self.anterior, self.boton_fecha, self.siguiente, self.hoy):
            control.pos_hint = {"center_y": 0.5}
            fechas.add_widget(control)
        contenido.add_widget(fechas)
        self.filtros = MDBoxLayout(adaptive_height=True, spacing=dp(6))
        self.boton_recurso = boton_contorno("Recurso", AZUL, lambda boton: self.abrir_menu(boton, recurso=True))
        self.boton_servicio = boton_contorno("Servicios", AZUL, lambda boton: self.abrir_menu(boton, recurso=False))
        self.filtros.add_widget(self.boton_recurso)
        self.filtros.add_widget(self.boton_servicio)
        contenido.add_widget(self.filtros)
        linea = MDBoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
        linea.add_widget(MDLabel(text="Calendario", bold=True, font_style="Label", role="large"))
        self.intervalo = MDLabel(font_style="Label", role="small", halign="right")
        linea.add_widget(self.intervalo)
        contenido.add_widget(linea)
        self.jornada = MDBoxLayout(orientation="vertical", spacing=dp(4))
        contenido.add_widget(self.jornada)
        layout.add_widget(contenido)
        layout.add_widget(BarraNavegacion(pantalla_actual="reservas"))
        self.add_widget(layout)
        self.bind(width=Clock.create_trigger(self.adaptar_ancho))

    def on_pre_enter(self, *args):
        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        if membresia is not None:
            id_establecimiento = membresia["establecimiento"]["id_establecimiento"]
            if puede_administrar_reservas(membresia, id_establecimiento):
                app.analitica.registrar("calendario_abierto")
        self.cambiar_orientacion(True)
        self.ancho_ampliado = self.width >= dp(560)
        self.cargar(posicion=self.posicion_guardada)
        self.posicion_guardada = None

    def on_pre_leave(self, *args):
        self.copia_offline = None
        self.cambiar_orientacion(False)
        self.version_carga += 1
        self.cargando = False
        self.cerrar_menu()
        self.cerrar_selector_fecha()
        self.datos_jornada = None
        self.panel = None
        self.jornada.clear_widgets()

    def volver(self, *args):
        app = MDApp.get_running_app()
        self.posicion_guardada = None
        self.manager.current = "reservas" if app.establecimiento_actual else "mis_establecimientos"

    def recargar(self, *args):
        app = MDApp.get_running_app()
        if getattr(app.sesion, "acceso_local", lambda: False)():
            app.revisar_conexion(forzar=True)
        self.cargar(posicion=self.posicion_actual())

    def posicion_actual(self):
        if self.panel is not None:
            return self.panel.scroll.scroll_x, self.panel.scroll.scroll_y
        return None

    def cargar(self, *args, posicion=None):
        if self.cargando or self.manager.current != self.name:
            return
        app = MDApp.get_running_app()
        if getattr(app.sesion, "acceso_local", lambda: False)():
            self.cargar_jornada_guardada(app, posicion)
            return
        membresia = app.establecimiento_actual
        establecimiento = membresia["establecimiento"] if membresia else {}
        id_establecimiento = establecimiento.get("id_establecimiento")
        ambito = app.sesion, id_establecimiento
        if self.ambito != ambito:
            self.ambito = ambito
            self.dia = self.id_recurso = self.id_servicio = None
            posicion = None
        self.header.cambiar_titulo(establecimiento.get("nombre", "Turtly Admin"))
        self.fecha.text = self.dia.strftime("%d/%m/%Y") if self.dia is not None else "Fecha"
        self.intervalo.text = ""
        self.cerrar_menu()
        self.datos_jornada = None
        self.panel = None
        if not puede_administrar_reservas(membresia, id_establecimiento):
            self.actualizar.disabled = True
            self.actualizar_controles(False)
            self.mostrar_mensaje("Selecciona un establecimiento al que tengas acceso.")
            return

        self.cargando = self.actualizar.disabled = True
        self.actualizar_controles(False)
        self.mostrar_mensaje("Cargando calendario…")
        version = self.version_carga
        sesion = app.sesion
        dia = self.dia

        def consultar():
            try:
                return obtener_jornada(sesion, id_establecimiento, dia), None, True
            except HTTPError as error:
                estado = error.response.status_code if error.response is not None else 401
                mensajes = {
                    401: "La sesión no está activa.",
                    403: "No tienes permiso para consultar este calendario.",
                }
                return None, mensajes.get(estado, "No se pudo cargar el calendario."), estado not in mensajes
            except RequestException:
                return None, "No se pudo conectar con el servidor.", True
            except ZoneInfoNotFoundError:
                return None, "No se pudo determinar la zona horaria del establecimiento.", True

        def completar(datos, mensaje, reintentar):
            if version != self.version_carga or self.manager.current != self.name:
                return
            self.cargando = False
            if app.sesion is not sesion or not puede_administrar_reservas(
                app.establecimiento_actual, id_establecimiento,
            ):
                self.actualizar.disabled = False
                self.mostrar_mensaje("Cambió el establecimiento o la sesión.", reintentar=True)
                return
            self.actualizar.disabled = not reintentar
            self.actualizar_controles(reintentar and self.dia is not None)
            if datos is None:
                self.mostrar_mensaje(mensaje, reintentar=reintentar)
                return
            try:
                self.mostrar_jornada(*datos, posicion=posicion)
            except (KeyError, TypeError, ValueError):
                self.mostrar_mensaje("El servidor devolvió una jornada inválida.", reintentar=True)

        ejecutar_tarea(
            tarea=consultar,
            al_completar=lambda resultado: completar(*resultado),
            al_error=lambda _: completar(None, "No se pudo cargar el calendario.", True),
        )

    def mostrar_mensaje(self, mensaje, reintentar=False):
        self.jornada.clear_widgets()
        panel = tarjeta(MDLabel(text=mensaje, halign="center", adaptive_height=True), color=BLANCO)
        if reintentar:
            panel.add_widget(boton_enlace("Reintentar", self.cargar))
        self.jornada.add_widget(panel)

    def cargar_jornada_guardada(self, app, posicion):
        membresia = app.establecimiento_actual
        if not membresia or not puede_administrar_reservas(membresia, membresia["establecimiento"]["id_establecimiento"]):
            self.mostrar_copia_offline(None, posicion)
            return
        sitio = membresia["establecimiento"]["id_establecimiento"]
        self.header.cambiar_titulo(membresia["establecimiento"]["nombre"])
        if self.ambito != (app.sesion, sitio):
            self.ambito = app.sesion, sitio
            self.dia = self.id_recurso = self.id_servicio = None
        dia, version, sesion = self.dia, self.version_carga, app.sesion
        self.cargando = True
        def leer():
            filas = [c for c in sesion.consultar_copias()
                     if c["ruta"] == f"/establecimientos/{sitio}/calendario/admin"]
            return next((c for c in filas if dia is None or c["params"].get("fecha") == dia.isoformat()), None)
        def completar(copia):
            if version == self.version_carga and self.manager.current == self.name:
                self.cargando = False
                self.mostrar_copia_offline(copia, posicion)
        ejecutar_tarea(leer, completar, lambda _: completar(None))

    def mostrar_copia_offline(self, copia, posicion):
        from services.fechas import mostrar_fecha_hora
        self.copia_offline = copia
        if copia is None:
            self.datos_jornada = None
            self.panel = None
            self.intervalo.text = ""
            self.fecha.text = self.dia.strftime("%d/%m/%Y") if self.dia else "Fecha"
            self.actualizar_controles(self.dia is not None)
            self.mostrar_mensaje("No hay información guardada para esta fecha.")
            return
        datos = copia["datos"]
        self.datos_jornada = None
        self.panel = None
        try:
            self.mostrar_jornada(
                date.fromisoformat(datos["fecha"]), ZoneInfo(datos["zona_horaria"]), datos["intervalo"],
                datos["horarios"], datos["reservas"], datos["bloqueos"],
                {int(k): v for k, v in datos["recursos"].items()},
                {int(k): v for k, v in datos["servicios"].items()}, posicion=posicion,
            )
            self.intervalo.text = "Guardado " + mostrar_fecha_hora(copia["fecha"], dispositivo=True)
        except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError):
            self.mostrar_mensaje("No se pudo mostrar la jornada guardada.")

    def actualizar_controles(self, fecha_disponible):
        for boton in (self.anterior, self.siguiente, self.boton_fecha, self.hoy):
            boton.disabled = not fecha_disponible
        self.boton_recurso.disabled = self.boton_servicio.disabled = True
        if self.datos_jornada is None:
            self.boton_recurso.children[0].text = "Recurso"
            self.boton_servicio.children[0].text = "Servicios"

    def cambiar_dia(self, dias):
        if self.dia is not None:
            try:
                self.ir_a_fecha(self.dia + timedelta(days=dias))
            except OverflowError:
                pass

    def ir_a_fecha(self, fecha):
        if self.cargando or (fecha is not None and fecha >= date.max):
            return
        self.dia = fecha
        self.cargar()

    def abrir_selector_fecha(self, *args):
        if self.dia is None or self.cargando or self.selector_fecha is not None:
            return
        fecha = self.dia
        self.selector_fecha = MDModalDatePicker(year=fecha.year, month=fecha.month, day=fecha.day)
        self.selector_fecha.bind(
            on_ok=self.elegir_fecha, on_cancel=self.cerrar_selector_fecha,
            on_dismiss=self.limpiar_selector_fecha,
        )
        self.selector_fecha.open()

    def elegir_fecha(self, selector, *args):
        fechas = selector.get_date()
        self.cerrar_selector_fecha()
        if fechas:
            self.ir_a_fecha(fechas[0])

    def cerrar_selector_fecha(self, *args):
        if self.selector_fecha is not None:
            selector, self.selector_fecha = self.selector_fecha, None
            selector.dismiss()

    def limpiar_selector_fecha(self, selector, *args):
        if self.selector_fecha is selector:
            self.selector_fecha = None

    def mostrar_jornada(self, fecha, zona, intervalo, horarios, reservas, bloqueos, recursos, servicios, posicion=None):
        self.dia = fecha
        self.fecha.text = f"{fecha:%d/%m/%Y}"
        self.actualizar_controles(True)
        if not recursos and not bloqueos:
            self.mostrar_mensaje("No hay reservas ni bloqueos para este día.")
            return
        recursos = recursos or {None: "Establecimiento"}
        self.datos_jornada = EjeJornada(fecha, zona, intervalo), horarios, reservas, bloqueos, recursos, servicios
        self.mostrar_recursos(posicion)

    def abrir_menu(self, boton, recurso):
        if self.datos_jornada is None:
            return
        self.cerrar_menu()
        if recurso:
            catalogo = self.datos_jornada[-2]
            opciones = list(catalogo.items())
            if self.ancho_ampliado:
                opciones.insert(0, (None, "Todos los recursos"))
        else:
            opciones = [(None, "Todos los servicios"), *self.datos_jornada[-1].items()]
        self.menu = MDDropdownMenu(
            caller=boton,
            items=[{"text": nombre, "on_release": lambda v=valor: self.seleccionar_filtro(recurso, v)}
                   for valor, nombre in opciones],
        )
        self.menu.open()

    def cerrar_menu(self):
        if self.menu is not None:
            self.menu.dismiss()
            self.menu = None

    def seleccionar_filtro(self, recurso, valor):
        self.cerrar_menu()
        posicion = self.posicion_actual()
        if recurso:
            self.id_recurso = valor
            if posicion is not None:
                posicion = (0, posicion[1])
        else:
            self.id_servicio = valor
        self.mostrar_recursos(posicion)

    def adaptar_ancho(self, _):
        ampliado = self.width >= dp(560)
        if ampliado == self.ancho_ampliado:
            return
        self.ancho_ampliado = ampliado
        self.cerrar_menu()
        if self.datos_jornada is not None:
            self.mostrar_recursos(self.posicion_actual())

    def mostrar_recursos(self, posicion=None):
        eje, horarios, reservas, bloqueos, recursos, servicios = self.datos_jornada
        id_visible = self.id_recurso if self.id_recurso in recursos else None
        if id_visible is None and not self.ancho_ampliado:
            id_visible = next(iter(recursos))
        visibles = recursos if id_visible is None else {id_visible: recursos[id_visible]}
        nombre_recurso = recursos.get(id_visible, "Todos los recursos")
        nombre_servicio = servicios.get(self.id_servicio, "Todos los servicios")
        self.boton_recurso.children[0].text = self.acortar(nombre_recurso)
        self.boton_servicio.children[0].text = self.acortar(nombre_servicio)
        self.boton_recurso.disabled = len(recursos) <= 1
        self.boton_servicio.disabled = not servicios
        self.intervalo.text = f"Intervalo de reserva: {eje.intervalo.total_seconds() / 60:g} min"
        ahora = datetime.now(timezone.utc)
        proyecciones = {}
        id_servicio = self.id_servicio if self.id_servicio in servicios else None

        def proyectar(id_recurso):
            if id_recurso not in proyecciones:
                franjas, marcas = eje.horarios(horarios, id_recurso)
                tramos = eje.ocupacion(reservas, bloqueos, id_recurso, ahora, id_servicio)
                proyecciones[id_recurso] = franjas, marcas, tramos
            return proyecciones[id_recurso]

        self.jornada.clear_widgets()
        leyenda = MDBoxLayout(size_hint_y=None, height=dp(22), spacing=dp(4))
        for texto, color in (("Horario de atención", AZUL_SUAVE), ("Fuera de horario", GRIS_SUAVE)):
            leyenda.add_widget(MDLabel(text=texto, halign="center", font_style="Label", role="small", md_bg_color=color))
        self.jornada.add_widget(leyenda)
        if not reservas and not bloqueos:
            self.jornada.add_widget(MDLabel(
                text="No hay reservas ni bloqueos para este día.", adaptive_height=True, halign="center",
            ))
        self.panel = PanelCalendario(eje, visibles, proyectar, self.ver_reserva, posicion)
        self.jornada.add_widget(self.panel)

    @staticmethod
    def acortar(nombre):
        return nombre if len(nombre) <= 18 else f"{nombre[:17]}…"

    def ver_reserva(self, id_reserva):
        app = MDApp.get_running_app()
        if self.datos_jornada is None or self.ambito is None:
            return
        membresia = app.establecimiento_actual
        sesion, id_establecimiento = self.ambito
        if app.sesion is not sesion:
            return
        if self.manager.current != self.name or not puede_administrar_reservas(membresia, id_establecimiento):
            return
        self.posicion_guardada = self.posicion_actual()
        detalle = self.manager.get_screen("detalle_reserva")
        detalle.preparar(id_establecimiento, id_reserva, pantalla_origen=self.name)
        self.manager.current = detalle.name
