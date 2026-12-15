from datetime import date

from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButtonText, MDIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.selectioncontrol import MDSwitch
from requests.exceptions import RequestException

from services.recurso_service import obtener_recursos
from services.reserva_service import obtener_reservas, obtener_resumen_reservas, puede_administrar_reservas
from services.servicio_service import obtener_servicios
from services.tareas import ejecutar_tarea
from views.barra_navegacion import BarraNavegacion
from views.componentes import (
    ajustar_ancho, boton_contorno, boton_enlace, boton_principal, campo_texto,
    chip, mostrar_dialogo, tarjeta,
)
from views.estilos import AZUL, BLANCO, FONDO, GRIS_ICONO, GUINDA
from views.formato_reservas import COLORES_ESTADO, horario_reserva
from views.header import Header


TAMANO_PAGINA = 20
CATALOGOS = {
    "id_recurso": ("Recurso", obtener_recursos),
    "id_servicio": ("Servicio", obtener_servicios),
}


class ReservasScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.id_establecimiento = None
        self.version_carga = 0
        self.cargando = False
        self.cargando_opciones = False
        self.menu = None
        self.dialogo = None
        self.filtros = {}
        self.filtros_entrada = None
        self.seleccion = {}
        self.catalogos = {}
        self.desplazamiento = 0
        self.reservas = []
        self.hay_siguiente = False
        self.error = None

        layout = MDBoxLayout(orientation="vertical", md_bg_color=FONDO)
        self.header = Header()
        self.actualizar = MDIconButton(
            icon="refresh", theme_icon_color="Custom", icon_color=BLANCO,
            pos_hint={"center_y": 0.5}, on_release=self.refrescar,
        )
        self.header.add_widget(self.actualizar)
        layout.add_widget(self.header)

        self.scroll = MDScrollView(do_scroll_x=False)
        contenido = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(10))
        ajustar_ancho(contenido)
        self.scroll.add_widget(contenido)
        layout.add_widget(self.scroll)

        titulo = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        titulo.add_widget(MDLabel(text="Reservas", bold=True, font_style="Title", role="large",
                                  adaptive_height=True, pos_hint={"center_y": 0.5}))
        self.boton_filtros = boton_enlace("Filtros", self.alternar_filtros)
        titulo.add_widget(self.boton_filtros)
        contenido.add_widget(titulo)

        self.boton_verificar_codigo = boton_contorno(
            "Verificar código", AZUL, self.abrir_verificacion, icono="key-outline",
        )
        self.boton_verificar_codigo.disabled = True
        contenido.add_widget(self.boton_verificar_codigo)
        self.boton_calendario = boton_contorno(
            "Calendario", AZUL, self.abrir_calendario, icono="calendar-month",
        )
        self.boton_calendario.disabled = True
        contenido.add_widget(self.boton_calendario)

        self.espacio_filtros = MDBoxLayout(orientation="vertical", adaptive_height=True)
        self.panel_filtros = self.crear_filtros()
        contenido.add_widget(self.espacio_filtros)

        self.resumen = MDLabel(adaptive_height=True, theme_text_color="Custom",
                              text_color=GRIS_ICONO, font_style="Body", role="small")
        contenido.add_widget(self.resumen)
        self.buscador = campo_texto("Buscar en esta página", "magnify")
        self.buscar = Clock.create_trigger(self.mostrar_reservas, 0.2)
        self.buscador.bind(text=self.buscar)
        contenido.add_widget(self.buscador)

        self.lista = MDBoxLayout(orientation="vertical", adaptive_height=True, spacing=dp(8))
        contenido.add_widget(self.lista)

        paginacion = MDBoxLayout(size_hint_y=None, height=dp(48), padding=(dp(12), 0),
                                spacing=dp(8), md_bg_color=BLANCO)
        self.anterior = boton_enlace("Anterior", lambda *_: self.cambiar_pagina(-1))
        self.siguiente = boton_enlace("Siguiente", lambda *_: self.cambiar_pagina(1))
        for boton in (self.anterior, self.siguiente):
            boton.pos_hint = {"center_y": 0.5}
        self.pagina = MDLabel(halign="center", font_style="Label", role="medium")
        paginacion.add_widget(self.anterior)
        paginacion.add_widget(self.pagina)
        paginacion.add_widget(self.siguiente)
        layout.add_widget(paginacion)
        layout.add_widget(BarraNavegacion(pantalla_actual="reservas"))
        self.add_widget(layout)

    def crear_filtros(self):
        self.selectores = {}
        filas = []
        for clave, titulo in (("estado", "Estado"), ("id_recurso", "Recurso"),
                              ("id_servicio", "Servicio")):
            boton = boton_contorno("Todos", AZUL, lambda _, c=clave: self.abrir_menu(c))
            self.selectores[clave] = boton
            fila = MDBoxLayout(adaptive_height=True, spacing=dp(8))
            fila.add_widget(MDLabel(text=titulo, size_hint_x=None, width=dp(60)))
            fila.add_widget(boton)
            filas.append(fila)

        self.desde = campo_texto("Desde")
        self.hasta = campo_texto("Hasta")
        fechas = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        fechas.add_widget(self.desde)
        fechas.add_widget(self.hasta)
        formato_fecha = MDLabel(
            text="Formato de fecha: AAAA-MM-DD", adaptive_height=True,
            theme_text_color="Custom", text_color=GRIS_ICONO, font_style="Body", role="small",
        )

        proximas = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        proximas.add_widget(MDLabel(text="Solo próximas", adaptive_height=True,
                                    pos_hint={"center_y": 0.5}))
        self.solo_proximas = MDSwitch()
        proximas.add_widget(self.solo_proximas)

        self.aviso_filtros = MDLabel(adaptive_height=True, theme_text_color="Custom",
                                    text_color=GUINDA, font_style="Body", role="small")
        acciones = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        self.limpiar = boton_enlace("Limpiar", self.limpiar_filtros)
        self.aplicar = boton_principal("Aplicar filtros", self.aplicar_filtros)
        acciones.add_widget(self.limpiar)
        acciones.add_widget(self.aplicar)
        return tarjeta(*filas, fechas, formato_fecha, proximas, self.aviso_filtros, acciones, color=BLANCO)

    def on_pre_enter(self, *args):
        app = MDApp.get_running_app()
        membresia = app.establecimiento_actual
        self.boton_verificar_codigo.disabled = self.boton_calendario.disabled = True
        if membresia is None:
            return
        establecimiento = membresia["establecimiento"]
        self.header.cambiar_titulo(establecimiento["nombre"])
        id_establecimiento = establecimiento["id_establecimiento"]
        sin_permiso = not puede_administrar_reservas(membresia, id_establecimiento)
        self.boton_calendario.disabled = sin_permiso
        self.boton_verificar_codigo.disabled = sin_permiso or getattr(app.sesion, "acceso_local", lambda: False)()
        filtros_entrada, self.filtros_entrada = self.filtros_entrada, None
        cambio_establecimiento = id_establecimiento != self.id_establecimiento
        if cambio_establecimiento:
            self.id_establecimiento = id_establecimiento
            self.catalogos.clear()
        if cambio_establecimiento or filtros_entrada is not None:
            self.resumen.text = ""
            self.filtros.clear()
            if filtros_entrada is not None:
                self.filtros.update(filtros_entrada)
            elif app.preferencias.obtener("solo_proximas"):
                self.filtros["solo_proximas"] = True
            self.actualizar_etiqueta_filtros()
            self.aviso_filtros.text = ""
            self.restaurar_filtros()
            self.buscador.text = ""
            self.desplazamiento = 0

        self.cargar_pagina(self.desplazamiento)
        self.cargar_opciones()

    def preparar_filtros(self, filtros):
        self.filtros_entrada = dict(filtros)

    def abrir_verificacion(self, *args):
        if self.manager.current == self.name and not self.boton_verificar_codigo.disabled:
            self.manager.current = "verificar_codigo"

    def abrir_calendario(self, *args):
        if self.manager.current == self.name and not self.boton_calendario.disabled:
            self.manager.current = "calendario"

    def on_pre_leave(self, *args):
        self.version_carga += 1
        self.cargando = False
        self.cargando_opciones = False
        self.buscar.cancel()
        self.espacio_filtros.clear_widgets()
        if self.menu is not None:
            self.menu.dismiss()
            self.menu = None
        if self.dialogo is not None:
            self.dialogo.dismiss()
            self.dialogo = None

    def carga_vigente(self, version):
        return version == self.version_carga and self.manager.current == self.name

    def refrescar(self, *args):
        if not self.cargando and not self.cargando_opciones:
            self.buscador.text = ""
            self.cargar_pagina(0)
            self.cargar_opciones()

    def cargar_opciones(self):
        self.cargando_opciones = True
        self.actualizar_controles()
        version = self.version_carga
        sesion = MDApp.get_running_app().sesion
        id_establecimiento = self.id_establecimiento

        def consultar():
            def leer(funcion, **kwargs):
                try:
                    respuesta = funcion(sesion, id_establecimiento, **kwargs)
                    if respuesta is not None and respuesta.status_code == 200:
                        return respuesta.json()
                except (RequestException, ValueError):
                    return None
                return None

            resumen = leer(obtener_resumen_reservas)
            catalogos = {
                clave: leer(funcion, incluir_inactivos=True)
                for clave, (_, funcion) in CATALOGOS.items()
            }
            return resumen, catalogos

        def completar(resultado):
            if not self.carga_vigente(version):
                return
            self.cargando_opciones = False
            resumen, catalogos = resultado
            self.catalogos.update({clave: datos for clave, datos in catalogos.items()
                                   if isinstance(datos, list)})
            if isinstance(resumen, dict):
                self.resumen.text = (
                    f"{resumen['total']} en total  ·  {resumen['pendientes']} pendientes"
                    f"  ·  {resumen['proximas']} próximas"
                )
            else:
                self.resumen.text = "Resumen del establecimiento no disponible."
            if any(not isinstance(datos, list) for datos in catalogos.values()):
                self.aviso_filtros.text = "Algún catálogo no se pudo cargar. Usa Actualizar para reintentar."
            else:
                self.aviso_filtros.text = ""
            self.actualizar_selectores()
            self.actualizar_controles()

        ejecutar_tarea(
            tarea=consultar,
            al_completar=completar,
            al_error=lambda _: completar((None, dict.fromkeys(CATALOGOS))),
        )

    def alternar_filtros(self, *args):
        if self.panel_filtros.parent:
            self.espacio_filtros.remove_widget(self.panel_filtros)
        else:
            self.restaurar_filtros()
            self.espacio_filtros.add_widget(self.panel_filtros)

    def restaurar_filtros(self):
        self.seleccion = {clave: self.filtros.get(clave) for clave in self.selectores}
        self.desde.text = self.filtros.get("fecha_desde", "")
        self.hasta.text = self.filtros.get("fecha_hasta", "")
        self.solo_proximas.active = self.filtros.get("solo_proximas", False)
        self.desde.error = self.hasta.error = False
        self.actualizar_selectores()

    def opciones_selector(self, clave):
        if clave == "estado":
            return [(estado, estado) for estado in COLORES_ESTADO]
        return [
            (item[clave], item["nombre"] if item["activo"] else f'{item["nombre"]} (inactivo)')
            for item in self.catalogos.get(clave, [])
        ]

    def actualizar_selectores(self):
        for clave, boton in self.selectores.items():
            valor = self.seleccion.get(clave)
            nombre = dict(self.opciones_selector(clave)).get(valor, "Todos" if valor is None else f"#{valor}")
            boton.children[0].text = nombre if len(nombre) <= 25 else f"{nombre[:24]}…"
            boton.disabled = clave != "estado" and clave not in self.catalogos and valor is None

    def abrir_menu(self, clave):
        if self.menu is not None:
            self.menu.dismiss()
        opciones = [(None, "Todos"), *self.opciones_selector(clave)]

        def seleccionar(valor):
            self.menu.dismiss()
            self.menu = None
            self.seleccion[clave] = valor
            self.actualizar_selectores()

        self.menu = MDDropdownMenu(
            caller=self.selectores[clave],
            items=[{"text": nombre, "on_release": lambda v=valor: seleccionar(v)}
                   for valor, nombre in opciones],
        )
        self.menu.open()

    def limpiar_filtros(self, *args):
        if self.cargando:
            return
        self.filtros.clear()
        self.restaurar_filtros()
        self.confirmar_filtros()

    def aplicar_filtros(self, *args):
        if self.cargando:
            return
        filtros = {clave: valor for clave, valor in self.seleccion.items() if valor is not None}
        for clave, campo in (("fecha_desde", self.desde), ("fecha_hasta", self.hasta)):
            campo.error = False
            texto = campo.text.strip()
            if not texto:
                continue
            try:
                fecha = date.fromisoformat(texto)
                if fecha.isoformat() != texto or (clave == "fecha_hasta" and fecha == date.max):
                    raise ValueError
            except ValueError:
                campo.error = True
                self.dialogo = mostrar_dialogo("Fecha inválida", "Ingresa una fecha válida en formato AAAA-MM-DD.")
                return
            filtros[clave] = texto
        desde = filtros.get("fecha_desde")
        hasta = filtros.get("fecha_hasta")
        if desde and hasta and desde > hasta:
            self.hasta.error = True
            self.dialogo = mostrar_dialogo("Rango inválido", "La fecha final debe ser igual o posterior a la inicial.")
            return
        if self.solo_proximas.active:
            filtros["solo_proximas"] = True
        self.filtros = filtros
        self.confirmar_filtros()

    def confirmar_filtros(self):
        MDApp.get_running_app().preferencias.guardar(
            "solo_proximas", self.filtros.get("solo_proximas", False),
        )
        self.espacio_filtros.clear_widgets()
        self.actualizar_etiqueta_filtros()
        self.buscador.text = ""
        self.cargar_pagina(0)

    def actualizar_etiqueta_filtros(self):
        self.boton_filtros.children[0].text = f"Filtros ({len(self.filtros)})" if self.filtros else "Filtros"

    def cambiar_pagina(self, direccion):
        if self.cargando:
            return
        nuevo = self.desplazamiento + direccion * TAMANO_PAGINA
        if nuevo >= 0 and (direccion < 0 or self.hay_siguiente):
            self.buscador.text = ""
            self.cargar_pagina(nuevo)

    def cargar_pagina(self, desplazamiento):
        if self.cargando or self.id_establecimiento is None:
            return
        self.cargando = True
        self.desplazamiento = desplazamiento
        self.error = None
        self.hay_siguiente = False
        self.reservas = []
        self.actualizar_controles()
        self.mostrar_reservas()
        self.scroll.scroll_y = 1
        version = self.version_carga
        sesion = MDApp.get_running_app().sesion
        id_establecimiento = self.id_establecimiento
        filtros = dict(self.filtros, limite=TAMANO_PAGINA + 1, desplazamiento=desplazamiento)

        def consultar():
            try:
                respuesta = obtener_reservas(sesion, id_establecimiento, filtros)
                if respuesta is None or respuesta.status_code == 401:
                    return None, "La sesión no está activa.", True
                if respuesta.status_code == 403:
                    return None, "No tienes acceso a las reservas de este establecimiento.", True
                if respuesta.headers.get("X-Turtly-Cache") and respuesta.status_code != 200:
                    return None, "No hay información guardada para esta sección."
                if respuesta.status_code in (409, 422):
                    detalle = respuesta.json().get("detail")
                    if isinstance(detalle, str):
                        return None, detalle
                if respuesta.status_code == 200:
                    datos = respuesta.json()
                    if isinstance(datos, list):
                        return datos, None
            except RequestException:
                return None, "No se pudo conectar con el servidor."
            except ValueError:
                return None, "El servidor devolvió una respuesta inválida."
            return None, "No se pudieron cargar las reservas."

        def completar(datos, error, acceso_denegado=False):
            if not self.carga_vigente(version):
                return
            self.cargando = False
            self.error = error
            if acceso_denegado:
                self.boton_verificar_codigo.disabled = self.boton_calendario.disabled = True
            if datos is not None:
                membresia = MDApp.get_running_app().establecimiento_actual
                sin_permiso = not puede_administrar_reservas(membresia, id_establecimiento)
                self.boton_calendario.disabled = sin_permiso
                self.boton_verificar_codigo.disabled = sin_permiso or getattr(sesion, "acceso_local", lambda: False)()
                self.hay_siguiente = len(datos) > TAMANO_PAGINA
                self.reservas = datos[:TAMANO_PAGINA]
            self.actualizar_controles()
            self.mostrar_reservas()

        ejecutar_tarea(
            tarea=consultar,
            al_completar=lambda resultado: completar(*resultado),
            al_error=lambda mensaje: completar(None, mensaje),
        )

    def actualizar_controles(self):
        self.actualizar.disabled = self.cargando or self.cargando_opciones
        self.aplicar.disabled = self.limpiar.disabled = self.cargando
        self.buscador.disabled = self.cargando or not self.reservas
        self.anterior.disabled = self.cargando or self.desplazamiento == 0
        self.siguiente.disabled = self.cargando or not self.hay_siguiente
        offline = getattr(MDApp.get_running_app().sesion, "acceso_local", lambda: False)()
        self.pagina.text = f"Página {self.desplazamiento // TAMANO_PAGINA + 1}" + (" · Parcial" if offline else "")

    def mostrar_reservas(self, *args):
        self.lista.clear_widgets()
        if self.cargando:
            self.mostrar_mensaje("Cargando reservas…")
        elif self.error:
            self.mostrar_mensaje(self.error)
            self.lista.add_widget(boton_enlace("Reintentar", lambda *_: self.cargar_pagina(self.desplazamiento)))
        elif not self.reservas:
            mensaje = "Todavía no hay reservas."
            if self.desplazamiento:
                mensaje = "No hay reservas para mostrar en esta página."
            elif self.filtros:
                mensaje = "No hay reservas con los filtros seleccionados."
            self.mostrar_mensaje(mensaje)
        else:
            busqueda = self.buscador.text.strip().casefold()
            for reserva in self.reservas:
                campos = (
                    f'#{reserva["id_reserva"]}', reserva.get("usuario", {}).get("nombre", ""),
                    reserva["servicio"]["nombre"], reserva["recurso"]["nombre"], reserva["estado"],
                )
                if any(busqueda in campo.casefold() for campo in campos):
                    self.lista.add_widget(self.crear_tarjeta(reserva))
            if not self.lista.children:
                self.mostrar_mensaje("No hay coincidencias en esta página.")

    def mostrar_mensaje(self, texto):
        self.lista.add_widget(MDLabel(text=texto, adaptive_height=True, halign="center"))

    def crear_tarjeta(self, reserva):
        estado = reserva["estado"]
        encabezado = MDBoxLayout(adaptive_height=True, spacing=dp(8))
        encabezado.add_widget(MDLabel(text=f'#{reserva["id_reserva"]}', bold=True))
        encabezado.add_widget(chip(estado, COLORES_ESTADO[estado]))
        cantidad = reserva["cantidad_personas"]
        personas = f'{cantidad} {"persona" if cantidad == 1 else "personas"}'
        return tarjeta(
            encabezado,
            MDLabel(text=reserva.get("usuario", {}).get("nombre", ""), bold=True, adaptive_height=True),
            MDLabel(text=f'{reserva["servicio"]["nombre"]}  ·  {reserva["recurso"]["nombre"]}',
                    adaptive_height=True, font_style="Body", role="medium"),
            MDLabel(text=f"{horario_reserva(reserva)}\n{personas}",
                    adaptive_height=True, font_style="Body", role="medium"),
            MDButtonText(text="Ver detalle", theme_text_color="Custom", text_color=AZUL),
            color=BLANCO,
            accion=lambda *_: self.ver_detalle(reserva["id_reserva"]),
        )

    def ver_detalle(self, id_reserva):
        if self.manager.current != self.name:
            return
        detalle = self.manager.get_screen("detalle_reserva")
        detalle.preparar(self.id_establecimiento, id_reserva)
        self.manager.current = detalle.name
