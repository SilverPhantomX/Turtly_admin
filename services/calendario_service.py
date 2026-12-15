from datetime import datetime
from zoneinfo import ZoneInfo

from requests.exceptions import HTTPError

from services.bloqueo_service import obtener_bloqueos
from services.configuracion_service import obtener_configuracion
from services.establecimiento_service import obtener_establecimiento_admin
from services.horario_service import obtener_horarios
from services.recurso_service import obtener_recursos
from services.reserva_service import obtener_reservas
from services.servicio_service import obtener_servicios


LIMITE_RESERVAS = 100


def _leer_respuesta(respuesta):
    if respuesta is None:
        raise HTTPError("No hay una sesión activa.")
    respuesta.raise_for_status()
    return respuesta.json()


def obtener_ocupacion_diaria(sesion, id_establecimiento, fecha):
    """Consulta las reservas y bloqueos activos que cruzan el día local."""
    dia = fecha.isoformat()
    rango = {"fecha_desde": dia, "fecha_hasta": dia}
    reservas = []
    while True:
        pagina = _leer_respuesta(obtener_reservas(
            sesion,
            id_establecimiento,
            filtros={
                **rango,
                "incluir_solapadas": True,
                "limite": LIMITE_RESERVAS,
                "desplazamiento": len(reservas),
            },
        ))
        reservas.extend(pagina)
        if len(pagina) < LIMITE_RESERVAS:
            break

    bloqueos = _leer_respuesta(obtener_bloqueos(
        sesion, id_establecimiento, incluir_pasados=True, **rango,
    ))
    return reservas, bloqueos


def obtener_jornada(sesion, id_establecimiento, fecha=None):
    establecimiento = _leer_respuesta(obtener_establecimiento_admin(sesion, id_establecimiento))
    zona = ZoneInfo(establecimiento["zona_horaria"])
    fecha = fecha if fecha is not None else datetime.now(zona).date()
    reservas, bloqueos = obtener_ocupacion_diaria(sesion, id_establecimiento, fecha)
    horarios = _leer_respuesta(obtener_horarios(sesion, id_establecimiento))
    configuracion = _leer_respuesta(obtener_configuracion(sesion, id_establecimiento))
    catalogo = _leer_respuesta(obtener_recursos(sesion, id_establecimiento, incluir_inactivos=True))
    ids_con_actividad = {r["id_recurso"] for r in reservas}
    ids_con_actividad.update(b["id_recurso"] for b in bloqueos)
    recursos = {
        r["id_recurso"]: r["nombre"] for r in catalogo
        if r["activo"] or r["id_recurso"] in ids_con_actividad
    }
    catalogo_servicios = _leer_respuesta(obtener_servicios(sesion, id_establecimiento, incluir_inactivos=True))
    servicios = {s["id_servicio"]: s["nombre"] for s in catalogo_servicios}
    if hasattr(sesion, "guardar_jornada"):
        sesion.guardar_jornada(id_establecimiento, fecha, zona.key, configuracion["intervalo_reserva_minutos"],
                               horarios, reservas, bloqueos, recursos, servicios)
    return fecha, zona, configuracion["intervalo_reserva_minutos"], horarios, reservas, bloqueos, recursos, servicios
