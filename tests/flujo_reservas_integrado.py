"""Conduce la UI real con un backend local y datos de turtly_db_test."""
import json
import sys
from time import monotonic
from tempfile import TemporaryDirectory
from unittest.mock import patch

from kivy.clock import Clock
from kivy.input.motionevent import MotionEvent
from kivy.metrics import dp
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.textfield import MDTextField

from main import TurtlyAdminApp
from services import sesion as almacenamiento_sesion
from services.logging_seguro import cerrar_logging
from services.sesion import Sesion
from views.componentes import TarjetaPulsable
from views.estilos import LOGO
from views.header import CampanaNotificaciones, Header
from views.portada import Portada


class ToquePrueba(MotionEvent):
    def depack(self, posicion):
        self.sx, self.sy = posicion
        self.profile = ["pos"]
        super().depack(posicion)


def comprobar_encabezado_y_gestion(app):
    encabezado = Header("Academia de Artes Musicales UCT", width=dp(320))
    campana = next(w for w in encabezado.children if isinstance(w, CampanaNotificaciones))
    app.notificaciones_sin_leer = 120
    encabezado.do_layout()
    encabezado.lbl_titulo.texture_update()
    assert encabezado.lbl_titulo.right <= campana.x
    assert encabezado.lbl_titulo.texture_size[1] <= encabezado.height
    assert campana.contador.text == "99+"
    app.notificaciones_sin_leer = 0

    portada = Portada()
    assert portada.marcador.opacity == 1
    portada.mostrar(LOGO)
    esperar(lambda: portada.marcador.opacity == 0, "carga de portada")
    assert Portada(url=LOGO).marcador.opacity == 0

    gestion = app.root.get_screen("gestion")
    with patch.object(gestion, "navegar") as navegar:
        gestion.crear_opcion("Recursos", "door-open", "recursos")
        boton = gestion.lista.children[0]
        boton.pos = (0, 0)
        boton.width = dp(280)
        for i, x in enumerate((dp(4), boton.width / 2, boton.width - dp(4))):
            toque = ToquePrueba("prueba", i, (x / 1000, boton.center_y / 1000), is_touch=True)
            toque.scale_for_screen(1001, 1001)
            boton.on_touch_down(toque)
            assert boton.state == "down"
            toque.grab_current = boton
            boton.on_touch_up(toque)
        assert navegar.call_count == 3
        assert all(llamada.args == ("recursos",) for llamada in navegar.call_args_list)


def esperar(condicion, descripcion):
    limite = monotonic() + 12
    while not condicion() and monotonic() < limite:
        Clock.tick()
    assert condicion(), f"Tiempo de espera agotado: {descripcion}"


def textos(widget):
    return [w.text for w in widget.walk(restrict=True) if hasattr(w, "text")]


def pulsar(raiz, texto):
    boton = next(
        w for w in raiz.walk(restrict=True)
        if isinstance(w, (MDButton, TarjetaPulsable))
        and any(isinstance(h, MDButtonText) and h.text == texto for h in w.children)
    )
    assert not boton.disabled, f"{texto} está deshabilitado"
    boton.dispatch("on_release")


def ejecutar(datos, directorio):
    # Las peticiones y los tokens son reales. El llavero del sistema queda fuera de la prueba.
    almacenamiento_sesion.guardar_token = lambda _: None
    almacenamiento_sesion.eliminar_token = lambda: None
    app = TurtlyAdminApp()
    app._user_data_dir = directorio
    app.root = app.build()
    comprobar_encabezado_y_gestion(app)
    inicio = app.root.get_screen("inicio")
    lista = app.root.get_screen("reservas")
    detalle = app.root.get_screen("detalle_reserva")
    verificacion = app.root.get_screen("verificar_codigo")
    id_est = datos["id_est"]
    ids = datos["reservas"]
    ruta = f"/establecimientos/{id_est}/reservas/admin"
    problemas = []

    def conectar(rol):
        sesion = Sesion()
        sesion.api.base_url = datos["url"]
        assert sesion.iniciar(datos["usuarios"][rol], "TurtlyTest2026!") == [], f"Inicio de {rol}"
        return sesion

    def entrar(rol, id_establecimiento=id_est):
        app.root.current = "carga"
        app.sesion = conectar(rol)
        respuesta = app.sesion.get("/auth/mis-establecimientos")
        assert respuesta.status_code == 200
        membresia = next(
            m for m in respuesta.json() if m["establecimiento"]["id_establecimiento"] == id_establecimiento
        )
        app.root.get_screen("mis_establecimientos").seleccionar_establecimiento(membresia)
        esperar(lambda: not inicio.cargas, "dashboard")

    def abrir_lista():
        app.root.current = "reservas"
        esperar(lambda: not lista.cargando and not lista.cargando_opciones, "listado de reservas")

    def abrir_detalle(i):
        abrir_lista()
        lista.ver_detalle(i)
        esperar(lambda: not detalle.cargando, f"detalle de {i}")

    def cambiar(boton, aceptar, estado, motivo=None):
        pulsar(detalle, boton)
        dialogo = detalle.dialogo_accion
        assert dialogo is not None
        if motivo is not None:
            next(w for w in dialogo.walk(restrict=True) if isinstance(w, MDTextField)).text = motivo
        pulsar(dialogo, aceptar)
        esperar(lambda: detalle.estado_reserva == estado, f"cambiar a {estado}")

    entrar("propietario")
    assert "24" in textos(inicio.resumen) and len(inicio.proximas.children) == 3
    proximas = list(inicio.proximas.children)
    inicio.alternar_proximas()
    assert inicio.proximas.parent is None and not inicio.cargas
    inicio.alternar_proximas()
    assert inicio.proximas.parent is inicio.espacio_proximas and proximas == inicio.proximas.children
    app.preferencias.guardar("solo_proximas", True)
    for titulo in inicio.CAMPOS:
        indicador = next(
            widget for widget in inicio.resumen.walk(restrict=True)
            if isinstance(widget, TarjetaPulsable) and titulo in textos(widget)
        )
        indicador.dispatch("on_release")
        esperar(lambda: not lista.cargando and not lista.cargando_opciones, titulo)
        assert app.root.current == "reservas"
        assert lista.filtros == inicio.FILTROS[inicio.CAMPOS[titulo]] and lista.desplazamiento == 0
        app.root.current = "inicio"
        esperar(lambda: not inicio.cargas, "regreso del filtro")
    inicio.abrir_indicador("total", id_est)
    esperar(lambda: not lista.cargando and not lista.cargando_opciones, "limpiar filtros desde Total")
    assert not lista.filtros
    app.root.current = "inicio"
    esperar(lambda: not inicio.cargas, "regreso desde Total")
    pulsar(inicio.proximas.children[-1], "Ver detalle")
    esperar(lambda: not detalle.cargando, "detalle desde el dashboard")
    detalle.volver()
    esperar(lambda: not inicio.cargas, "regreso al dashboard")
    assert app.root.current == "inicio"
    abrir_lista()
    assert len(lista.reservas) == 20 and lista.hay_siguiente
    pulsar(lista, "Siguiente")
    esperar(lambda: not lista.cargando, "segunda página")
    assert len(lista.reservas) == 4 and lista.siguiente.disabled
    pulsar(lista, "Anterior")
    esperar(lambda: not lista.cargando, "regreso a primera página")
    lista.alternar_filtros()
    lista.seleccion.update(estado="Pendiente", id_recurso=datos["id_recurso"])
    lista.desde.text = lista.hasta.text = datos["fecha"]
    lista.solo_proximas.active = True
    pulsar(lista, "Aplicar filtros")
    esperar(lambda: not lista.cargando, "filtros de reservas")
    assert ids[0] in {r["id_reserva"] for r in lista.reservas}
    assert all(r["estado"] == "Pendiente" for r in lista.reservas)
    lista.buscador.text = f"#{ids[0]}"
    esperar(lambda: len(lista.lista.children) == 1, "buscador de la página")
    pulsar(lista.lista.children[0], "Ver detalle")
    esperar(lambda: detalle.estado_reserva == "Pendiente", "detalle pendiente")
    cambiar("Confirmar", "Confirmar", "Confirmada")
    detalle.volver()
    esperar(lambda: not lista.cargando, "reconsulta de pendientes tras confirmar")
    assert ids[0] not in {r["id_reserva"] for r in lista.reservas}
    print("Dashboard, detalle, paginación, filtros, búsqueda y confirmación verificados.")

    entrar("administrador")
    abrir_detalle(ids[1])
    cambiar("Rechazar", "Rechazar", "Rechazada")
    abrir_detalle(ids[3])
    cambiar("Cancelar reserva", "Cancelar reserva", "Cancelada", "Mantenimiento")
    assert "Mantenimiento" in textos(detalle.datos)
    entrar("trabajador")
    abrir_detalle(ids[2])
    assert "Cancelar reserva" not in textos(detalle.datos)
    cambiar("Confirmar", "Confirmar", "Confirmada")
    cambiar("Cancelar reserva", "Cancelar reserva", "Cancelada")
    assert "Motivo de cancelación" not in textos(detalle.datos)
    abrir_detalle(ids[9])
    assert detalle.estado_reserva == "Pendiente"
    assert not {"Confirmar", "Rechazar", "Cancelar reserva"}.intersection(textos(detalle.datos))
    abrir_detalle(ids[4])
    if "Cancelar reserva" in textos(detalle.datos):
        problemas.append("Una reserva que ya terminó todavía ofrece Cancelar reserva.")
    cambiar("Finalizar", "Finalizar", "Finalizada")
    abrir_detalle(ids[5])
    cambiar("Marcar inasistencia", "Marcar", "No asistió")
    print("Rechazo, cancelaciones con/sin motivo, finalización e inasistencia verificados.")

    abrir_lista()
    pulsar(lista, "Verificar código")
    verificacion.campo.text = "ABC"
    pulsar(verificacion, "Verificar y registrar ingreso")
    assert verificacion.campo.error
    verificacion.campo.text = datos["codigo"].lower()
    pulsar(verificacion, "Verificar y registrar ingreso")
    esperar(lambda: not verificacion.verificando, "registro del ingreso")
    assert "Ingreso registrado" in textos(verificacion.resultado)
    pulsar(verificacion.resultado, "Ver reserva")
    esperar(lambda: not detalle.cargando, "detalle tras registrar ingreso")
    if "Ingreso registrado" not in textos(detalle.datos) or "Cancelar reserva" in textos(detalle.datos):
        problemas.append("El detalle no refleja el ingreso registrado y ofrece Cancelar reserva.")
    abrir_detalle(ids[7])
    if "Marcar inasistencia" in textos(detalle.datos):
        problemas.append("El detalle ofrece marcar inasistencia a un cliente que ya ingresó.")
    cambiar("Finalizar", "Finalizar", "Finalizada")
    abrir_lista()
    pulsar(lista, "Verificar código")
    verificacion.campo.text = datos["codigo"]
    pulsar(verificacion, "Verificar y registrar ingreso")
    esperar(lambda: not verificacion.verificando, "rechazo de un código reutilizado")
    assert "El ingreso ya fue registrado." in textos(verificacion.resultado)
    print("Verificación, registro y rechazo de un segundo ingreso verificados.")

    ajeno = conectar("ajeno")
    cliente = conectar("cliente")
    for sesion in (ajeno, cliente):
        assert sesion.get(ruta).status_code == 403
        assert sesion.patch(f"{ruta}/{ids[8]}/estado", datos={"estado": "Confirmada"}).status_code == 403
        assert sesion.post(f"{ruta}/verificar-codigo", datos={"codigo_acceso": datos["codigo"]}).status_code == 403
    assert ajeno.get(f"/establecimientos/{datos['ajeno']}/reservas/admin/{ids[0]}").status_code == 404
    assert cliente.api.get(f"{ruta}/resumen").status_code == 401
    entrar("propietario", datos["otro"])
    assert "0" in textos(inicio.resumen) and "No hay próximas reservas." in textos(inicio.proximas)
    entrar("trabajador")
    abrir_detalle(ids[8])
    propietario = conectar("propietario")
    resultado = propietario.patch(f"/establecimientos/{id_est}/personal/{datos['membresia_trabajador']}/desactivar")
    assert resultado.status_code == 200
    pulsar(detalle, "Confirmar")
    pulsar(detalle.dialogo_accion, "Confirmar")
    esperar(lambda: "No tienes permiso para modificar esta reserva." in textos(detalle.datos), "revocación de permiso")
    assert "Confirmar" not in textos(detalle.datos)
    abrir_lista()
    assert "No tienes acceso a las reservas de este establecimiento." in textos(lista.lista)
    assert lista.boton_verificar_codigo.disabled and not lista.reservas
    app.root.current = "verificar_codigo"
    verificacion.campo.text = datos["codigo"]
    pulsar(verificacion, "Verificar y registrar ingreso")
    esperar(lambda: not verificacion.verificando, "acceso revocado al registrar ingreso")
    assert verificacion.boton_verificar.disabled and not verificacion.campo.text
    app.root.current = "inicio"
    esperar(lambda: not inicio.cargas, "dashboard con acceso revocado")
    assert inicio.verificar_acceso.disabled and inicio.ver_reservas.disabled
    print("Aislamiento, autenticación, cambio de establecimiento y revocación de permisos verificados.")
    assert not problemas, "\n".join(problemas)

    entrar("propietario")
    app.root.current = "mis_establecimientos"
    selector = app.root.current_screen
    esperar(lambda: not selector.procesando, "establecimientos antes de salir")
    token = app.sesion.access_token
    app.sesion.access_token = "token-de-prueba-invalido"
    with patch("main.mostrar_dialogo") as confirmar:
        selector.boton_cerrar.dispatch("on_release")
        confirmar.assert_called_once()
        assert app.sesion.esta_activa()
        confirmar.call_args.args[2][-1][1]()
    esperar(lambda: app.root.current == "login", "cierre desde Mis establecimientos")
    assert app.establecimiento_actual is None and not app.sesion.esta_activa()
    assert app.sesion.api.get("/auth/perfil", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    conectar("propietario")


if __name__ == "__main__":
    with TemporaryDirectory() as directorio:
        try:
            ejecutar(json.load(sys.stdin), directorio)
        finally:
            cerrar_logging()
