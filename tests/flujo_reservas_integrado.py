"""Conduce la UI real con un backend local y datos de turtly_db_test."""
import json
import sys
from time import monotonic

from kivy.clock import Clock
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.textfield import MDTextField

from main import TurtlyAdminApp
from services import sesion as almacenamiento_sesion
from services.sesion import Sesion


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
        if isinstance(w, MDButton) and any(isinstance(h, MDButtonText) and h.text == texto for h in w.children)
    )
    assert not boton.disabled, f"{texto} está deshabilitado"
    boton.dispatch("on_release")


def ejecutar(datos):
    # Las peticiones y los tokens son reales. El llavero del sistema queda fuera de la prueba.
    almacenamiento_sesion.guardar_token = lambda _: None
    almacenamiento_sesion.eliminar_token = lambda: None
    app = TurtlyAdminApp()
    app.root = app.build()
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


if __name__ == "__main__":
    ejecutar(json.load(sys.stdin))
