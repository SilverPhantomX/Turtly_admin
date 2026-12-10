from kivy.metrics import dp
from kivy.utils import escape_markup
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from requests.exceptions import RequestException

from services.personal_service import (
    cambiar_estado_membresia, cambiar_rol_personal, incorporar_personal, obtener_personal, puede_cambiar_roles,
    puede_consultar_personal, roles_para_incorporar,
)
from services.tareas import ejecutar_tarea
from views.barra_navegacion import BarraNavegacion
from views.componentes import (
    ajustar_ancho, boton_contorno, boton_enlace, boton_principal, campo_texto, chip, mostrar_dialogo, tarjeta,
)
from views.estilos import AZUL, BLANCO, FONDO, GRIS_ICONO, GUINDA, VERDE
from views.header import Header


ROLES_ALTERNATIVOS = {"trabajador": "administrador", "administrador": "trabajador"}


class PersonalScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.version_carga = 0
        self.cargando = False
        self.operacion = None
        self.incorporacion_denegada = False
        self.cambio_rol_denegado = False
        self.dialogo_accion = None
        self.botones_miembro = []
        self.rol_nuevo = None
        self.menu_roles = None

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        self.header = Header()
        volver = MDIconButton(
            icon="arrow-left", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.volver,
        )
        self.header.add_widget(volver, index=len(self.header.children))
        self.actualizar = MDIconButton(
            icon="refresh", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.cargar,
        )
        self.header.add_widget(self.actualizar)
        layout.add_widget(self.header)

        self.scroll = MDScrollView(do_scroll_x=False)
        contenido = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(10))
        ajustar_ancho(contenido)
        contenido.add_widget(MDLabel(text="Personal", bold=True, font_style="Title",
                                    role="large", adaptive_height=True))
        self.boton_nuevo = boton_contorno(
            "Incorporar personal", AZUL, self.abrir_formulario, icono="account-plus-outline",
        )
        self.acciones = MDBoxLayout(orientation="vertical", adaptive_height=True)
        contenido.add_widget(self.acciones)
        self.avisos = MDBoxLayout(orientation="vertical", adaptive_height=True)
        self.espacio_formulario = MDBoxLayout(orientation="vertical", adaptive_height=True)
        self.formulario = self.crear_formulario()
        contenido.add_widget(self.espacio_formulario)
        contenido.add_widget(self.avisos)
        self.lista = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(8))
        contenido.add_widget(self.lista)
        self.scroll.add_widget(contenido)
        layout.add_widget(self.scroll)
        layout.add_widget(BarraNavegacion(pantalla_actual="gestion"))
        self.add_widget(layout)

    def on_pre_enter(self, *args):
        membresia = MDApp.get_running_app().establecimiento_actual
        self.incorporacion_denegada = False
        self.cambio_rol_denegado = False
        self.header.cambiar_titulo(membresia["establecimiento"]["nombre"] if membresia else "Turtly Admin")
        self.scroll.scroll_y = 1
        self.cargar()

    def on_pre_leave(self, *args):
        self.version_carga += 1
        self.cargando = False
        if self.dialogo_accion is not None:
            self.dialogo_accion.dismiss()
            self.dialogo_accion = None
        self.limpiar_formulario()
        self.avisos.clear_widgets()
        self.lista.clear_widgets()
        self.botones_miembro.clear()

    def volver(self, *args):
        seleccion = MDApp.get_running_app().establecimiento_actual
        self.manager.current = "gestion" if seleccion is not None else "mis_establecimientos"

    def cargar(self, *args):
        if self.manager.current != self.name or self.cargando:
            return
        if self.operacion:
            self.actualizar_acciones()
            self.mostrar_mensaje(self.operacion)
            return

        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        if not puede_consultar_personal(membresia):
            self.actualizar.disabled = True
            self.actualizar_acciones()
            self.mostrar_mensaje("No tienes acceso al personal del establecimiento.", error=True)
            return

        id_establecimiento = membresia["establecimiento"]["id_establecimiento"]
        version = self.version_carga
        sesion = app.sesion
        self.cargando = self.actualizar.disabled = True
        self.actualizar_acciones()
        self.mostrar_mensaje("Cargando personal…")

        def consultar():
            try:
                return obtener_personal(sesion, id_establecimiento, incluir_inactivos=True), None
            except RequestException:
                return None, "No se pudo conectar con el servidor."

        def completar(respuesta, error=None):
            if version != self.version_carga or self.manager.current != self.name:
                return
            self.cargando = False
            seleccion = app.establecimiento_actual
            if (app.sesion is not sesion or seleccion is not membresia
                    or not puede_consultar_personal(seleccion)
                    or seleccion["establecimiento"]["id_establecimiento"] != id_establecimiento):
                self.mostrar_mensaje("La selección del establecimiento cambió.", error=True)
                return

            codigo = respuesta.status_code if respuesta is not None else 401
            if error is None and codigo in (401, 403):
                mensaje = "La sesión no está activa." if codigo == 401 else "No tienes acceso al personal del establecimiento."
                self.invalidar_seleccion(mensaje)
                return

            self.actualizar.disabled = False
            self.actualizar_acciones()
            if error is None and codigo == 200:
                try:
                    self.mostrar_personal(respuesta.json(), id_establecimiento)
                    return
                except (AttributeError, KeyError, TypeError, ValueError):
                    error = "El servidor devolvió un listado inválido."

            self.mostrar_mensaje(error or "No se pudo cargar el personal.", error=True, reintentar=True)

        ejecutar_tarea(
            tarea=consultar,
            al_completar=lambda resultado: completar(*resultado),
            al_error=lambda mensaje: completar(None, mensaje),
        )

    def invalidar_seleccion(self, mensaje):
        MDApp.get_running_app().establecimiento_actual = None
        self.actualizar.disabled = True
        self.actualizar_acciones()
        self.mostrar_mensaje(mensaje, error=True)

    def crear_formulario(self):
        self.correo = campo_texto("Correo electrónico", "email-outline")
        self.correo.bind(text=self.limpiar_error_correo)
        self.selector_rol = boton_contorno("Trabajador", AZUL, self.abrir_roles)
        fila_rol = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        fila_rol.add_widget(MDLabel(text="Rol", size_hint_x=None, width=dp(42)))
        fila_rol.add_widget(self.selector_rol)

        botones = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        self.cerrar = boton_enlace("Cerrar", self.cerrar_formulario)
        self.guardar = boton_principal("Incorporar", self.enviar_incorporacion)
        botones.add_widget(self.cerrar)
        botones.add_widget(self.guardar)
        return tarjeta(
            MDLabel(text="Usa el correo de una cuenta registrada.", adaptive_height=True,
                    font_style="Body", role="medium"),
            self.correo, fila_rol, botones, color=BLANCO,
        )

    def roles_disponibles(self):
        if self.incorporacion_denegada:
            return ()
        return roles_para_incorporar(MDApp.get_running_app().establecimiento_actual)

    def actualizar_acciones(self):
        roles = self.roles_disponibles()
        abierto = self.formulario.parent is not None
        if abierto and self.rol_nuevo not in roles:
            self.limpiar_formulario()
            abierto = False
        if roles and not abierto:
            if self.boton_nuevo.parent is None:
                self.acciones.add_widget(self.boton_nuevo)
        else:
            self.acciones.clear_widgets()
        ocupado = self.cargando or bool(self.operacion)
        self.boton_nuevo.disabled = self.guardar.disabled = ocupado or not roles
        self.correo.disabled = ocupado
        self.selector_rol.disabled = ocupado or len(roles) < 2
        self.cerrar.disabled = bool(self.operacion)
        for boton in self.botones_miembro:
            boton.disabled = ocupado

    def abrir_formulario(self, *args):
        roles = self.roles_disponibles()
        if (self.manager.current != self.name or not roles or self.cargando
                or self.operacion or self.formulario.parent is not None):
            return
        self.rol_nuevo = roles[0]
        self.selector_rol.children[0].text = self.rol_nuevo.capitalize()
        self.avisos.clear_widgets()
        self.espacio_formulario.add_widget(self.formulario)
        self.actualizar_acciones()

    def abrir_roles(self, *args):
        roles = self.roles_disponibles()
        if len(roles) < 2 or self.selector_rol.disabled or self.menu_roles is not None:
            return

        def seleccionar(rol):
            self.rol_nuevo = rol
            self.selector_rol.children[0].text = rol.capitalize()
            menu.dismiss()
            self.cerrar_roles(menu)

        menu = MDDropdownMenu(
            caller=self.selector_rol,
            items=[{"text": rol.capitalize(), "on_release": lambda r=rol: seleccionar(r)} for rol in roles],
        )
        self.menu_roles = menu
        menu.bind(on_dismiss=self.cerrar_roles)
        menu.open()

    def cerrar_roles(self, menu):
        if self.menu_roles is menu:
            self.menu_roles = None

    def cerrar_formulario(self, *args):
        if self.operacion:
            return
        self.limpiar_formulario()
        self.avisos.clear_widgets()
        self.actualizar_acciones()

    def limpiar_formulario(self):
        if self.menu_roles is not None:
            self.menu_roles.dismiss()
            self.menu_roles = None
        self.correo.focus = False
        self.correo.text = ""
        self.correo.error = False
        self.rol_nuevo = None
        self.espacio_formulario.clear_widgets()

    def limpiar_error_correo(self, *args):
        self.correo.error = False
        self.avisos.clear_widgets()

    def enviar_incorporacion(self, *args):
        rol = self.rol_nuevo
        if (self.manager.current != self.name or self.formulario.parent is None or self.cargando
                or self.operacion or rol not in self.roles_disponibles()):
            return
        correo = self.correo.text.strip()
        usuario, _, dominio = correo.rpartition("@")
        if not usuario or not dominio or len(correo) > 255 or any(c.isspace() for c in correo):
            self.correo.error = True
            self.mostrar_aviso("Ingresa un correo electrónico válido.", error=True)
            return

        self.correo.focus = False
        self.ejecutar_operacion(
            lambda sesion, id_est: incorporar_personal(sesion, id_est, correo, rol),
            "Incorporando personal…", self.resultado_incorporacion,
        )

    def ejecutar_operacion(self, enviar, mensaje, resultado):
        if self.manager.current != self.name or self.cargando or self.operacion:
            return
        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        id_establecimiento = membresia["establecimiento"]["id_establecimiento"]
        sesion = app.sesion
        version = self.version_carga
        self.operacion = mensaje
        self.actualizar.disabled = True
        self.actualizar_acciones()
        self.mostrar_aviso(mensaje)

        def completar(respuesta, error=False):
            self.operacion = None
            if self.manager.current != self.name:
                return
            self.actualizar.disabled = False
            self.actualizar_acciones()
            if (version != self.version_carga or app.establecimiento_actual is not membresia
                    or app.sesion is not sesion
                    or membresia["establecimiento"]["id_establecimiento"] != id_establecimiento):
                self.cargar()
                return
            resultado(respuesta, error)

        ejecutar_tarea(
            tarea=lambda: enviar(sesion, id_establecimiento),
            al_completar=completar,
            al_error=lambda _: completar(None, error=True),
        )

    def resultado_incorporacion(self, respuesta, error):
        if error:
            self.mostrar_aviso("No se pudo confirmar la incorporación. Revisa el listado antes de volver a intentar.",
                               error=True)
            self.cargar()
            return
        codigo = respuesta.status_code if respuesta is not None else 401
        if codigo == 201:
            self.limpiar_formulario()
            self.mostrar_aviso("Miembro incorporado.")
            self.cargar()
            return

        if codigo in (401, 403):
            self.incorporacion_denegada = True
            self.limpiar_formulario()
            self.actualizar_acciones()
            self.cargar()
        mensajes = {
            401: "La sesión no está activa.",
            403: "No tienes permiso para incorporar personal con ese rol.",
            404: "El usuario no está registrado o está inactivo.",
            409: "No se pudo incorporar al usuario por un conflicto de membresía.",
            422: "Revisa el correo electrónico y el rol.",
        }
        mensaje = mensajes.get(codigo, "No se pudo incorporar al usuario.")
        if codigo == 409:
            try:
                detalle = respuesta.json().get("detail")
                if detalle in ("El usuario ya pertenece al establecimiento",
                               "La membresía existe y debe ser reactivada"):
                    mensaje = f"{detalle}."
            except (AttributeError, ValueError):
                pass
        self.mostrar_aviso(mensaje, error=True)
        if codigo == 409:
            self.cargar()

    def mostrar_aviso(self, texto, error=False):
        self.avisos.clear_widgets()
        self.avisos.add_widget(MDLabel(
            text=texto, adaptive_height=True, theme_text_color="Custom",
            text_color=GUINDA if error else VERDE,
        ))

    def rol_alternativo(self, miembro):
        membresia = MDApp.get_running_app().establecimiento_actual
        if (self.cambio_rol_denegado or not puede_cambiar_roles(membresia) or not miembro["activo"]
                or miembro["id_establecimiento"] != membresia["establecimiento"]["id_establecimiento"]):
            return None
        return ROLES_ALTERNATIVOS.get(miembro["rol"])

    def solicitar_cambio_rol(self, miembro):
        if (self.manager.current != self.name or self.cargando or self.operacion
                or self.dialogo_accion is not None):
            return
        rol = self.rol_alternativo(miembro)
        if rol is None:
            return
        version = self.version_carga
        nombre = escape_markup(miembro["usuario"]["nombre"])
        self.confirmar_accion(
            "Cambiar rol",
            f"¿Cambiar el rol de {nombre} de {miembro['rol']} a {rol}?",
            "Cambiar rol", lambda: self.enviar_cambio_rol(miembro, rol, version),
        )

    def confirmar_accion(self, titulo, pregunta, texto_confirmar, confirmar):
        self.dialogo_accion = mostrar_dialogo(
            titulo, pregunta, [("Volver", None), (texto_confirmar, confirmar)],
        )
        self.dialogo_accion.bind(on_dismiss=self.cerrar_dialogo_accion)

    def cerrar_dialogo_accion(self, dialogo):
        if self.dialogo_accion is dialogo:
            self.dialogo_accion = None

    def enviar_cambio_rol(self, miembro, rol, version):
        if rol is None or version != self.version_carga or self.rol_alternativo(miembro) != rol:
            return
        self.ejecutar_operacion(
            lambda sesion, id_est: cambiar_rol_personal(sesion, id_est, miembro["id_membresia"], rol),
            "Cambiando rol…", self.resultado_cambio_rol,
        )

    def resultado_cambio_rol(self, respuesta, error):
        codigo = respuesta.status_code if respuesta is not None else 401
        mensajes = {
            200: "Rol actualizado.",
            401: "La sesión no está activa.",
            403: "No tienes permiso para cambiar el rol.",
            404: "El integrante ya no está disponible.",
            409: "El estado de la membresía cambió. Revisa el listado.",
            422: "El servidor rechazó el rol seleccionado.",
        }
        mensaje = mensajes.get(codigo, "No se pudo cambiar el rol.")
        if error:
            mensaje = "No se pudo confirmar el cambio de rol. Revisa el listado antes de volver a intentar."
        elif codigo in (401, 403):
            self.cambio_rol_denegado = True
        self.mostrar_aviso(mensaje, error=error or codigo != 200)
        self.cargar()

    def puede_cambiar_estado(self, miembro):
        membresia = MDApp.get_running_app().establecimiento_actual
        return (
            miembro["rol"] in roles_para_incorporar(membresia)
            and miembro["id_establecimiento"] == membresia["establecimiento"]["id_establecimiento"]
            and (miembro["activo"] or miembro["usuario"]["activo"])
        )

    def solicitar_cambio_estado(self, miembro):
        if (self.manager.current != self.name or self.cargando or self.operacion
                or self.dialogo_accion is not None or not self.puede_cambiar_estado(miembro)):
            return

        activar = not miembro["activo"]
        accion = "Reactivar" if activar else "Desactivar"
        efecto = "recuperará el acceso" if activar else "perderá el acceso"
        nombre = escape_markup(miembro["usuario"]["nombre"])
        version = self.version_carga
        self.confirmar_accion(
            f"{accion} membresía",
            f"{nombre} {efecto} a este establecimiento.",
            accion, lambda: self.enviar_cambio_estado(miembro, activar, version),
        )

    def enviar_cambio_estado(self, miembro, activar, version):
        if version != self.version_carga or activar == miembro["activo"] or not self.puede_cambiar_estado(miembro):
            return
        self.ejecutar_operacion(
            lambda sesion, id_est: cambiar_estado_membresia(sesion, id_est, miembro["id_membresia"], activar),
            "Reactivando membresía…" if activar else "Desactivando membresía…",
            lambda respuesta, error: self.resultado_cambio_estado(respuesta, error, activar),
        )

    def resultado_cambio_estado(self, respuesta, error, activar):
        codigo = respuesta.status_code if respuesta is not None else 401
        mensajes = {
            200: "Membresía reactivada." if activar else "Membresía desactivada.",
            401: "La sesión no está activa.",
            403: "No tienes permiso para cambiar el estado de esta membresía.",
            404: "El integrante ya no está disponible.",
            409: "No se pudo cambiar el estado de la membresía.",
        }
        mensaje = mensajes.get(codigo, "No se pudo actualizar la membresía.")
        if error or codigo >= 500:
            mensaje = "No se pudo confirmar el cambio. Revisa el listado antes de volver a intentar."
        elif codigo == 409:
            try:
                if respuesta.json().get("detail") == "La cuenta del usuario está inactiva":
                    mensaje = "La cuenta del usuario está inactiva."
            except (AttributeError, ValueError):
                pass
        self.mostrar_aviso(mensaje, error=error or codigo != 200)
        self.cargar()

    def mostrar_personal(self, personal, id_establecimiento):
        if not isinstance(personal, list):
            raise ValueError
        if not personal:
            self.mostrar_mensaje("No hay miembros en este establecimiento.")
            return

        if any(miembro["id_establecimiento"] != id_establecimiento for miembro in personal):
            raise ValueError
        seleccion = MDApp.get_running_app().establecimiento_actual
        membresia_actual = next(
            (miembro for miembro in personal if miembro["id_membresia"] == seleccion.get("id_membresia")), None,
        )
        if membresia_actual is not None:
            if not membresia_actual["activo"] or not membresia_actual["usuario"]["activo"]:
                self.invalidar_seleccion("No tienes acceso al personal del establecimiento.")
                return
            seleccion["rol"] = membresia_actual["rol"]
        self.botones_miembro.clear()
        tarjetas = [self.crear_tarjeta(miembro) for miembro in personal]
        self.lista.clear_widgets()
        for tarjeta_miembro in tarjetas:
            self.lista.add_widget(tarjeta_miembro)
        self.actualizar_acciones()

    def crear_tarjeta(self, miembro):
        usuario = miembro["usuario"]
        activo = miembro["activo"]
        cabecera = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        cabecera.add_widget(MDLabel(
            text=miembro["rol"].capitalize(), bold=True, font_style="Label", role="medium",
        ))
        cabecera.add_widget(chip("Membresía activa" if activo else "Membresía inactiva",
                                 VERDE if activo else GRIS_ICONO))

        filas = [
            cabecera,
            MDLabel(text=usuario["nombre"], bold=True, adaptive_height=True),
            MDLabel(text=usuario["correo"], adaptive_height=True, font_style="Body", role="medium"),
        ]
        if not usuario["activo"]:
            filas.append(MDLabel(
                text="Cuenta desactivada", adaptive_height=True, font_style="Body", role="small",
                theme_text_color="Custom", text_color=GUINDA,
            ))
        if self.rol_alternativo(miembro) is not None:
            cambiar_rol = boton_enlace("Cambiar rol", lambda *_: self.solicitar_cambio_rol(miembro))
            self.botones_miembro.append(cambiar_rol)
            filas.append(cambiar_rol)
        if self.puede_cambiar_estado(miembro):
            cambiar_estado = boton_enlace(
                "Desactivar membresía" if activo else "Reactivar membresía",
                lambda *_: self.solicitar_cambio_estado(miembro),
            )
            self.botones_miembro.append(cambiar_estado)
            filas.append(cambiar_estado)
        return tarjeta(*filas, color=BLANCO)

    def mostrar_mensaje(self, texto, error=False, reintentar=False):
        self.lista.clear_widgets()
        self.botones_miembro.clear()
        self.lista.add_widget(MDLabel(
            text=texto, adaptive_height=True, theme_text_color="Custom",
            text_color=GUINDA if error else GRIS_ICONO,
        ))
        if reintentar:
            self.lista.add_widget(boton_enlace("Reintentar", self.cargar))
