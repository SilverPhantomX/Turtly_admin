from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButtonText, MDIconButton
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDIcon, MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView

from services.reserva_service import obtener_reservas, obtener_resumen_reservas, puede_administrar_reservas
from services.tareas import ejecutar_tarea
from views.barra_navegacion import BarraNavegacion
from views.componentes import (
    TarjetaPulsable, ajustar_ancho, boton_contorno, boton_enlace, chip, mostrar_dialogo, tarjeta, visible_en_scroll,
)
from views.estilos import AZUL, AZUL_SUAVE, BLANCO, BORDE, FONDO, GRIS_ICONO, GUINDA
from views.formato_reservas import COLORES_ESTADO, horario_reserva
from views.header import Header


LIMITE_PROXIMAS = 3


class InicioScreen(MDScreen):
    CAMPOS = {
        "Total": "total", "Próximas": "proximas", "Pendientes": "pendientes",
        "Confirmadas": "confirmadas", "Finalizadas": "finalizadas",
        "Canceladas": "canceladas", "Rechazadas": "rechazadas",
        "Expiradas": "expiradas", "No asistieron": "no_asistio",
    }
    FILTROS = {
        "total": {}, "proximas": {"solo_proximas": True},
        "pendientes": {"estado": "Pendiente"}, "confirmadas": {"estado": "Confirmada"},
        "finalizadas": {"estado": "Finalizada"}, "canceladas": {"estado": "Cancelada"},
        "rechazadas": {"estado": "Rechazada"}, "expiradas": {"estado": "Expirada"},
        "no_asistio": {"estado": "No asistió"},
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.version_carga = 0
        self.cargas = set()

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        header = Header()
        self.actualizar = MDIconButton(
            icon="refresh", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.cargar_dashboard, disabled=True,
        )
        header.add_widget(self.actualizar)
        layout.add_widget(header)

        self.scroll = MDScrollView(do_scroll_x=False)
        contenido = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(10))
        ajustar_ancho(contenido)
        self.lbl_nombre = MDLabel(bold=True, font_style="Title", role="large", adaptive_height=True)
        self.lbl_establecimiento = MDLabel(
            adaptive_height=True, theme_text_color="Custom", text_color=GRIS_ICONO,
        )
        contenido.add_widget(self.lbl_nombre)
        contenido.add_widget(self.lbl_establecimiento)
        contenido.add_widget(boton_enlace("Cambiar establecimiento", self.volver))

        self.titulo_resumen = self.titulo("Resumen de reservas")
        contenido.add_widget(self.titulo_resumen)
        self.resumen = MDBoxLayout(orientation="vertical", adaptive_height=True)
        contenido.add_widget(self.resumen)

        fila_proximas = MDBoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        plegar = TarjetaPulsable(
            spacing=dp(8), color_base=FONDO, md_bg_color=FONDO, on_release=self.alternar_proximas,
        )
        self.flecha_proximas = MDIcon(icon="chevron-up", pos_hint={"center_y": 0.5})
        plegar.add_widget(self.flecha_proximas)
        titulo_proximas = self.titulo("Próximas reservas")
        titulo_proximas.pos_hint = {"center_y": 0.5}
        plegar.add_widget(titulo_proximas)
        fila_proximas.add_widget(plegar)
        self.ver_reservas = boton_enlace("Ver reservas", lambda *_: self.navegar("reservas"))
        self.ver_reservas.pos_hint = {"center_y": 0.5}
        fila_proximas.add_widget(self.ver_reservas)
        self.proximas = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(8))
        self.espacio_proximas = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(8))
        self.espacio_proximas.add_widget(fila_proximas)
        contenido.add_widget(self.espacio_proximas)
        self.mostrar_seccion_proximas(not MDApp.get_running_app().preferencias.obtener("proximas_minimizadas"))

        contenido.add_widget(self.titulo("Accesos rápidos"))
        accesos = MDGridLayout(cols=2, adaptive_height=True, spacing=dp(8))
        for titulo, pantalla in (
            ("Reservas", "reservas"),
            ("Calendario", "calendario"),
            ("Verificar acceso", "verificar_codigo"),
            ("Gestión", "gestion"),
        ):
            boton = boton_contorno(titulo, AZUL, lambda _, destino=pantalla: self.navegar(destino))
            if pantalla == "verificar_codigo":
                self.verificar_acceso = boton
            elif pantalla == "reservas":
                self.acceso_reservas = boton
            accesos.add_widget(boton)
        contenido.add_widget(accesos)
        self.scroll.add_widget(contenido)
        layout.add_widget(self.scroll)
        layout.add_widget(BarraNavegacion(pantalla_actual="inicio"))
        self.add_widget(layout)

    @staticmethod
    def titulo(texto):
        return MDLabel(text=texto, bold=True, font_style="Title", role="medium", adaptive_height=True)

    def on_pre_enter(self, *args):
        membresia = MDApp.get_running_app().establecimiento_actual
        if membresia is None:
            return
        self.actualizar_configuracion(registrar=False)
        establecimiento = membresia["establecimiento"]
        id_establecimiento = establecimiento["id_establecimiento"]
        self.lbl_nombre.text = establecimiento["nombre"]
        publicacion = "Publicado" if establecimiento["publicado"] else "No publicado"
        self.lbl_establecimiento.text = f"{membresia['rol'].capitalize()}  ·  {publicacion}"
        autorizado = puede_administrar_reservas(membresia, id_establecimiento)
        self.actualizar.disabled = not autorizado
        self.habilitar_accesos_reservas(autorizado)
        if autorizado:
            self.cargar_dashboard()
        else:
            self.mostrar_mensaje(self.resumen, "No tienes acceso al resumen de reservas.", error=True)
            self.mostrar_mensaje(self.proximas, "No tienes acceso a las próximas reservas.", error=True)

    def actualizar_configuracion(self, _dt=0, *, registrar=True):
        if self.manager.current != self.name:
            return
        app = MDApp.get_running_app()
        if app.establecimiento_actual is None:
            return
        app.configuracion_remota.recargar()
        texto, variante = app.configuracion_remota.presentacion(app.analitica.sesion)
        self.titulo_resumen.text = texto
        if registrar and visible_en_scroll(self.titulo_resumen, self.scroll):
            app.analitica.registrar_variante(variante)

    def on_pre_leave(self, *args):
        self.version_carga += 1
        self.cargas.clear()
        self.resumen.clear_widgets()
        self.proximas.clear_widgets()

    def cargar_dashboard(self, *args):
        if self.manager.current != self.name or self.cargas:
            return
        membresia = MDApp.get_running_app().establecimiento_actual
        if membresia is not None:
            self.habilitar_accesos_reservas(
                puede_administrar_reservas(membresia, membresia["establecimiento"]["id_establecimiento"]),
            )
        self.cargar_seccion(self.resumen, obtener_resumen_reservas, self.mostrar_resumen)
        self.cargar_seccion(self.proximas, self.consultar_proximas, self.mostrar_proximas)

    def habilitar_accesos_reservas(self, habilitados):
        offline = getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)()
        self.ver_reservas.disabled = self.acceso_reservas.disabled = not habilitados
        self.verificar_acceso.disabled = not habilitados or offline

    def mostrar_seccion_proximas(self, visible):
        if visible and self.proximas.parent is None:
            self.espacio_proximas.add_widget(self.proximas)
        elif not visible and self.proximas.parent is not None:
            self.espacio_proximas.remove_widget(self.proximas)
        self.flecha_proximas.icon = "chevron-up" if visible else "chevron-down"

    def alternar_proximas(self, *args):
        visible = self.proximas.parent is None
        self.mostrar_seccion_proximas(visible)
        MDApp.get_running_app().preferencias.guardar("proximas_minimizadas", not visible)

    def abrir_indicador(self, campo, id_establecimiento):
        app = MDApp.get_running_app()
        if self.manager.current != self.name or not puede_administrar_reservas(
            app.establecimiento_actual, id_establecimiento
        ):
            return
        self.manager.get_screen("reservas").preparar_filtros(self.FILTROS[campo])
        self.manager.current = "reservas"

    @staticmethod
    def consultar_proximas(sesion, id_establecimiento):
        return obtener_reservas(sesion, id_establecimiento, {
            "solo_proximas": True, "limite": LIMITE_PROXIMAS,
        })

    def cargar_seccion(self, seccion, consultar, mostrar):
        if self.manager.current != self.name or seccion in self.cargas:
            return
        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        if membresia is None:
            return
        id_establecimiento = membresia["establecimiento"]["id_establecimiento"]
        if not puede_administrar_reservas(membresia, id_establecimiento):
            return

        self.cargas.add(seccion)
        self.actualizar.disabled = True
        self.mostrar_mensaje(seccion, "Cargando resumen…" if seccion is self.resumen else "Cargando próximas reservas…")
        version = self.version_carga
        sesion = app.sesion

        def completar(respuesta, error=None):
            if version != self.version_carga or self.manager.current != self.name:
                return
            self.cargas.discard(seccion)
            autorizado = puede_administrar_reservas(app.establecimiento_actual, id_establecimiento)
            self.actualizar.disabled = bool(self.cargas) or not autorizado
            if not autorizado:
                return

            codigo = respuesta.status_code if respuesta is not None else 401
            if error is None and codigo == 200:
                try:
                    mostrar(respuesta.json(), id_establecimiento)
                    if respuesta.headers.get("X-Turtly-Cache") and seccion is self.proximas:
                        seccion.add_widget(MDLabel(text="Próximas reservas guardadas · Datos parciales", adaptive_height=True))
                    return
                except (AttributeError, KeyError, TypeError, ValueError):
                    error = "El servidor devolvió una respuesta inválida."

            if error is None and codigo in (401, 403):
                self.habilitar_accesos_reservas(False)
                mensaje = "La sesión no está activa." if codigo == 401 else "No tienes acceso a estos datos de reservas."
                self.mostrar_mensaje(seccion, mensaje, error=True)
                return

            if respuesta is not None and respuesta.headers.get("X-Turtly-Cache"):
                self.mostrar_mensaje(seccion, "No hay información guardada para esta sección.")
                return
            self.mostrar_mensaje(seccion, error or "No se pudieron cargar los datos.", error=True)
            seccion.add_widget(boton_enlace(
                "Reintentar", lambda *_: self.cargar_seccion(seccion, consultar, mostrar),
            ))

        ejecutar_tarea(
            tarea=lambda: consultar(sesion, id_establecimiento),
            al_completar=completar,
            al_error=lambda mensaje: completar(None, mensaje),
        )

    def mostrar_resumen(self, datos, id_establecimiento):
        if datos["id_establecimiento"] != id_establecimiento:
            raise ValueError
        indicadores = MDGridLayout(cols=3, adaptive_height=True, spacing=dp(8))
        indicadores.bind(width=lambda grid, ancho: setattr(grid, "cols", 3 if ancho >= dp(270) else 2))
        for titulo, campo in self.CAMPOS.items():
            tarjeta_indicador = TarjetaPulsable(
                orientation="vertical", size_hint_y=None, height=dp(58),
                padding=(dp(4), dp(4)), radius=[dp(12)], line_color=BORDE, md_bg_color=AZUL_SUAVE,
                on_release=lambda _, clave=campo: self.abrir_indicador(clave, id_establecimiento),
            )
            tarjeta_indicador.add_widget(MDLabel(
                text=str(datos.get(campo, "—")), bold=True, halign="center", font_style="Headline", role="small",
            ))
            tarjeta_indicador.add_widget(MDLabel(
                text=titulo, halign="center", font_style="Label", role="medium", adaptive_height=True,
            ))
            indicadores.add_widget(tarjeta_indicador)
        self.resumen.clear_widgets()
        self.resumen.add_widget(indicadores)

    def mostrar_proximas(self, reservas, id_establecimiento):
        if not isinstance(reservas, list):
            raise ValueError
        if not reservas:
            self.mostrar_mensaje(self.proximas, "No hay próximas reservas.")
            return

        tarjetas = []
        for reserva in reservas:
            if reserva["id_establecimiento"] != id_establecimiento:
                raise ValueError
            id_reserva = reserva["id_reserva"]
            estado = reserva["estado"]
            encabezado = MDBoxLayout(adaptive_height=True, spacing=dp(8))
            encabezado.add_widget(MDLabel(text=f"#{id_reserva}", bold=True))
            encabezado.add_widget(chip(estado, COLORES_ESTADO[estado]))
            tarjetas.append(tarjeta(
                encabezado,
                MDLabel(text=horario_reserva(reserva), bold=True, font_style="Body", role="medium",
                        adaptive_height=True),
                MDLabel(text=f'{reserva["servicio"]["nombre"]}  ·  {reserva["recurso"]["nombre"]}',
                        font_style="Body", role="medium", adaptive_height=True),
                MDLabel(text=reserva.get("usuario", {}).get("nombre", ""), font_style="Body", role="medium",
                        adaptive_height=True, theme_text_color="Custom", text_color=GRIS_ICONO),
                MDButtonText(text="Ver detalle", theme_text_color="Custom", text_color=AZUL),
                color=BLANCO,
                accion=lambda _, r=id_reserva: self.abrir_detalle(id_establecimiento, r),
            ))
        self.proximas.clear_widgets()
        for tarjeta_reserva in tarjetas:
            self.proximas.add_widget(tarjeta_reserva)

    @staticmethod
    def mostrar_mensaje(seccion, texto, error=False):
        seccion.clear_widgets()
        seccion.add_widget(MDLabel(
            text=texto, adaptive_height=True, theme_text_color="Custom",
            text_color=GUINDA if error else GRIS_ICONO,
        ))

    def abrir_detalle(self, id_establecimiento, id_reserva):
        membresia = MDApp.get_running_app().establecimiento_actual
        if self.manager.current == self.name and puede_administrar_reservas(membresia, id_establecimiento):
            detalle = self.manager.get_screen("detalle_reserva")
            detalle.preparar(id_establecimiento, id_reserva, pantalla_origen=self.name)
            self.manager.current = detalle.name

    def navegar(self, pantalla):
        if self.manager.has_screen(pantalla):
            self.manager.current = pantalla
        else:
            mostrar_dialogo("Turtly Admin", "Esta funcionalidad está en desarrollo.")

    def volver(self, *args):
        MDApp.get_running_app().establecimiento_actual = None
        self.manager.current = "mis_establecimientos"
