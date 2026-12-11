"""Comprueba la vista diaria con la API local y una falla de conexión controlada."""
import json
import sys
from datetime import datetime
from math import isclose
from unittest.mock import patch

from kivy.base import EventLoop
from kivy.core.window import Window
from requests.exceptions import ConnectionError

from main import TurtlyAdminApp
from services import sesion as almacenamiento_sesion
from services.sesion import Sesion
from tests.flujo_reservas_integrado import esperar, pulsar, textos
from views.grilla_calendario import BloqueReserva


def dibujar_en_ventana(raiz, size=(400, 600)):
    Window.size = size
    Window.add_widget(raiz)
    try:
        for _ in range(4):
            EventLoop.idle()
        Window.dispatch("on_draw")
    finally:
        Window.remove_widget(raiz)


def ejecutar(datos):
    with patch.object(almacenamiento_sesion, "guardar_token"):
        app = TurtlyAdminApp()
        app.root = app.build()
        app.root.size = (400, 600)
        app.sesion.api.base_url = datos["url"]
        assert app.sesion.iniciar(datos["correo"], "TurtlyTest2026!") == []

    lista = app.root.get_screen("reservas")
    calendario = app.root.get_screen("calendario")
    respuesta = app.sesion.get("/auth/mis-establecimientos")
    assert respuesta.status_code == 200
    membresias = {m["establecimiento"]["id_establecimiento"]: m for m in respuesta.json()}

    def abrir(id_est):
        app.root.get_screen("mis_establecimientos").seleccionar_establecimiento(membresias[id_est])
        inicio = app.root.get_screen("inicio")
        esperar(lambda: not inicio.cargas, "cambio de establecimiento")
        app.root.current = "reservas"
        esperar(lambda: not lista.cargando and not lista.cargando_opciones, "listado de reservas")
        pulsar(lista, "Calendario")
        assert app.root.current == "calendario"
        assert "Cargando calendario…" in textos(calendario.jornada)
        assert calendario.actualizar.disabled
        esperar(lambda: not calendario.cargando, "carga diaria")

    abrir(datos["id_est"])
    assert calendario.fecha.text == datos["fecha"]
    calendario.seleccionar_filtro(True, datos["id_recurso"])
    dibujar_en_ventana(app.root)
    grilla = calendario.panel.columnas[0]
    reserva, bloqueo = grilla.tramos
    assert reserva.titulo.startswith(f"Reserva #{datos['id_reserva']} ·")
    assert reserva.estado == "Confirmada" and reserva.inicio == 0
    assert bloqueo.titulo == "Bloqueo general"
    assert isclose(
        grilla.y_minuto(reserva.inicio) - grilla.y_minuto(reserva.fin),
        2 * (grilla.y_minuto(bloqueo.inicio) - grilla.y_minuto(bloqueo.fin)),
    )
    assert grilla.franjas == [(490, 1020)]
    assert grilla.marcas_intervalo[:3] == [490, 515, 540]
    assert calendario.intervalo.text == "Intervalo de reserva: 25 min"
    calendario.seleccionar_filtro(False, datos["otro_servicio"])
    dibujar_en_ventana(app.root)
    grilla = calendario.panel.columnas[0]
    assert grilla.tramos[0].otro_servicio

    calendario.panel.scroll.scroll_y = 0.7
    bloque = next(w for w in grilla.children if isinstance(w, BloqueReserva))
    bloque.dispatch("on_release")
    detalle = app.root.get_screen("detalle_reserva")
    assert app.root.current == detalle.name
    esperar(lambda: not detalle.cargando, "detalle de reserva desde calendario")
    assert detalle.estado_reserva == "Confirmada"
    detalle.volver()
    esperar(lambda: not calendario.cargando, "regreso al calendario")
    dibujar_en_ventana(app.root)
    assert calendario.fecha.text == datos["fecha"]
    assert calendario.id_servicio == datos["otro_servicio"]
    assert calendario.id_recurso == datos["id_recurso"]
    assert isclose(calendario.panel.scroll.scroll_y, 0.7)

    calendario.anterior.dispatch("on_release")
    esperar(lambda: not calendario.cargando, "jornada anterior")
    assert calendario.fecha.text == datos["ayer"]
    dibujar_en_ventana(app.root)
    assert calendario.panel.columnas[0].tramos[0].fin == 1440
    calendario.siguiente.dispatch("on_release")
    esperar(lambda: not calendario.cargando, "jornada siguiente")
    assert calendario.fecha.text == datos["fecha"]
    pulsar(calendario, "Hoy")
    esperar(lambda: not calendario.cargando, "volver a hoy")
    assert calendario.fecha.text == datos["fecha"]
    calendario.abrir_selector_fecha()
    selector = calendario.selector_fecha
    assert selector is not None
    ayer = datetime.strptime(datos["ayer"], "%d/%m/%Y").date()
    selector.sel_year, selector.sel_month, selector.sel_day = ayer.year, ayer.month, ayer.day
    selector.dispatch("on_ok")
    esperar(lambda: not calendario.cargando, "fecha elegida en el selector")
    assert calendario.fecha.text == datos["ayer"]
    pulsar(calendario, "Hoy")
    esperar(lambda: not calendario.cargando, "regresar a hoy desde el selector")

    calendario.seleccionar_filtro(True, None)
    dibujar_en_ventana(app.root, (950, 550))
    assert len(calendario.panel.recursos) == 10
    assert 1 < len(calendario.panel.columnas) < 10
    calendario.panel.scroll.scroll_x = 1
    dibujar_en_ventana(app.root, (950, 550))
    assert 9 in calendario.panel.columnas and 0 not in calendario.panel.columnas
    assert calendario.panel.cabecera_scroll.scroll_x == calendario.panel.scroll.scroll_x
    dibujar_en_ventana(app.root)
    assert len(calendario.panel.recursos) == 1

    calendario.seleccionar_filtro(True, datos["segundo_recurso"])
    dibujar_en_ventana(app.root)
    grilla = calendario.panel.columnas[0]
    assert [tramo.titulo for tramo in grilla.tramos] == ["Bloqueo general", "Bloqueo de recurso"]
    assert [tramo.carril for tramo in grilla.tramos] == [0, 1]
    dibujar_en_ventana(app.root)

    with patch("views.calendario.obtener_jornada", side_effect=ConnectionError()):
        calendario.cargar()
        assert "Cargando calendario…" in textos(calendario.jornada)
        esperar(lambda: not calendario.cargando, "error de conexión")
        assert "No se pudo conectar con el servidor." in textos(calendario.jornada)
        assert calendario.fecha.text == datos["fecha"]

    pulsar(calendario, "Reintentar")
    esperar(lambda: not calendario.cargando, "reintento")
    dibujar_en_ventana(app.root)
    assert "Bloqueo general" in textos(calendario.jornada)
    assert calendario.id_recurso == datos["segundo_recurso"]
    calendario.volver()
    assert app.root.current == "reservas"
    abrir(datos["vacio"])
    assert "No hay reservas ni bloqueos para este día." in textos(calendario.jornada)
    with patch.object(almacenamiento_sesion, "guardar_token"):
        app.sesion = Sesion()
        app.sesion.api.base_url = datos["url"]
        assert app.sesion.iniciar(datos["correo_cliente"], "TurtlyTest2026!") == []
    calendario.recargar()
    esperar(lambda: not calendario.cargando, "permiso denegado al consultar calendario")
    assert "No tienes permiso para consultar este calendario." in textos(calendario.jornada)
    assert calendario.panel is None and calendario.actualizar.disabled


if __name__ == "__main__":
    ejecutar(json.load(sys.stdin))
