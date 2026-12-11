"""Comprueba el aviso de una reserva creada por un cliente real de la API."""
import json
import sys
from unittest.mock import patch

from kivy.base import EventLoop
from kivy.core.window import Window

from main import TurtlyAdminApp
from services import sesion as almacenamiento_sesion
from services.sesion import Sesion
from tests.flujo_reservas_integrado import esperar, pulsar, textos
from views.header import CampanaNotificaciones


def ejecutar(datos):
    with patch.object(almacenamiento_sesion, "guardar_token"):
        app = TurtlyAdminApp()
        app.root = app.build()
        app.sesion.api.base_url = datos["url"]
        assert app.sesion.iniciar(datos["propietario"], "TurtlyTest2026!") == []
        cliente = Sesion()
        cliente.api.base_url = datos["url"]
        assert cliente.iniciar(datos["cliente"], "TurtlyTest2026!") == []

    membresias = app.sesion.get("/auth/mis-establecimientos").json()
    membresia = next(m for m in membresias if m["establecimiento"]["id_establecimiento"] == datos["id_est"])
    app.root.get_screen("mis_establecimientos").seleccionar_establecimiento(membresia)
    app.avisos.INTERVALO = 0.25
    app.avisos.reanudar()
    Window.add_widget(app.root)
    try:
        esperar(lambda: app.avisos.ultima == 0, "primer sondeo sin avisos")
        creada = cliente.post(f"/establecimientos/{datos['id_est']}/reservas", datos=datos["reserva"])
        assert creada.status_code == 201, creada.text
        id_reserva = creada.json()["id_reserva"]
        esperar(lambda: app.notificaciones_sin_leer == 1 and app.avisos.aviso is not None, "aviso entrante")
        EventLoop.idle()
        campana = next(w for w in app.root.current_screen.walk() if isinstance(w, CampanaNotificaciones))
        assert campana.contador.text == "1"
        campana.dispatch("on_release")
        bandeja = app.root.get_screen("notificaciones")
        esperar(lambda: not bandeja.ocupado, "bandeja")
        assert app.root.current == bandeja.name
        assert "Nueva reserva pendiente" in textos(bandeja.lista)
        pulsar(bandeja, "Ver reserva")
        detalle = app.root.get_screen("detalle_reserva")
        esperar(lambda: app.root.current == detalle.name and not detalle.cargando, "detalle desde un aviso")
        assert detalle.titulo.text == f"Reserva #{id_reserva}"
        detalle.volver()
        esperar(lambda: not bandeja.ocupado and app.notificaciones_sin_leer == 0, "volver con aviso leído")
        assert "Leída" in " ".join(textos(bandeja.lista))
        app.avisos.pausar()
        cancelada = cliente.patch(f"/reservas/mis-reservas/{id_reserva}/cancelar", datos={})
        assert cancelada.status_code == 200, cancelada.text
        assert app.notificaciones_sin_leer == 0
        app.avisos.reanudar()
        esperar(lambda: "Reserva cancelada" in textos(bandeja.lista), "avisos al volver al primer plano")
        pulsar(bandeja, "Marcar todas como leídas")
        esperar(lambda: not bandeja.ocupado and app.notificaciones_sin_leer == 0, "lectura masiva")
    finally:
        app.avisos.pausar()
        Window.remove_widget(app.root)


if __name__ == "__main__":
    ejecutar(json.load(sys.stdin))
