"""Adaptadores de las consultas guardadas para las vistas administrativas."""
from datetime import date, datetime, time, timedelta, timezone
import json
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from requests import Response

SIN_COPIA = "No hay información guardada para esta sección."


def respuesta_local(datos, fecha=None, *, codigo=200):
    salida = Response()
    salida.status_code = codigo
    salida._content = json.dumps(datos, ensure_ascii=False).encode("utf-8")
    salida.encoding = "utf-8"
    salida.headers["X-Turtly-Cache"] = "1"
    if fecha:
        salida.headers["X-Turtly-Actualizado"] = fecha
    return salida


def faltante():
    return respuesta_local({"detail": SIN_COPIA}, codigo=503)


def mensaje_copia(respuesta, defecto):
    if respuesta is not None and getattr(respuesta, "headers", {}).get("X-Turtly-Cache"):
        return SIN_COPIA
    return defecto


def fecha_local(valor):
    try:
        return date.fromisoformat(valor)
    except (ValueError, TypeError):
        return None


def fusionar_reservas(copias, ruta, filtros, zona_horaria=None):
    versiones = {}
    paginas = [c for c in copias if c["ruta"] == ruta and isinstance(c["datos"], list)]
    for copia in copias:  # La copia más reciente reemplaza las anteriores, aunque provenga del detalle.
        datos = copia["datos"]
        if copia["ruta"] == ruta and isinstance(datos, list):
            reservas = datos
        elif copia["ruta"].startswith(ruta + "/") and isinstance(datos, dict) and "id_reserva" in datos:
            reservas = [datos]
        else:
            continue
        for r in reservas:
            if isinstance(r, dict) and type(r.get("id_reserva")) is int:
                versiones.setdefault(r["id_reserva"], r)
    if not paginas and not versiones:
        return faltante()
    hoy = datetime.now(timezone.utc)
    try:
        zona = ZoneInfo(zona_horaria) if zona_horaria else timezone.utc
    except (ValueError, ZoneInfoNotFoundError):
        zona = timezone.utc
    desde, hasta = fecha_local(filtros.get("fecha_desde")), fecha_local(filtros.get("fecha_hasta"))
    inicio_limite = datetime.combine(desde, time.min, zona) if desde else None
    fin_limite = datetime.combine(hasta + timedelta(days=1), time.min, zona) if hasta else None
    visibles = []
    for r in versiones.values():
        if any(filtros.get(k) is not None and filtros[k] != r.get(k) for k in ("estado", "id_servicio", "id_recurso")):
            continue
        try:
            inicio = datetime.fromisoformat(r["fecha_inicio"])
            termino = datetime.fromisoformat(r["fecha_termino"])
        except (KeyError, TypeError, ValueError):
            continue
        if inicio.utcoffset() is None or termino.utcoffset() is None:
            continue
        if filtros.get("solo_proximas") and (inicio < hoy or r.get("estado") not in {"Confirmada", "Pendiente"}):
            continue
        if inicio_limite and (termino <= inicio_limite if filtros.get("incluir_solapadas") else inicio < inicio_limite):
            continue
        if fin_limite and inicio >= fin_limite:
            continue
        visibles.append((inicio, r))
    visibles.sort(key=lambda item: (item[0], item[1]["id_reserva"]), reverse=not filtros.get("solo_proximas"))
    primero = filtros.get("desplazamiento", 0)
    limite = filtros.get("limite", 20)
    fecha = next(c["fecha"] for c in copias if c["ruta"] == ruta or c["ruta"].startswith(ruta + "/"))
    return respuesta_local([r for _, r in visibles[primero:primero + limite]], fecha)


def consulta(copias, ruta, params, zona=None):
    coincidencias = [c for c in copias if c["ruta"] == ruta]
    if ruta.endswith("/reservas/admin"):
        return fusionar_reservas(copias, ruta, params, zona)
    prefijo, _, id_reserva = ruta.rpartition("/")
    if prefijo.endswith("/reservas/admin") and id_reserva.isdecimal():
        for c in copias:
            if c["ruta"] == ruta and isinstance(c["datos"], dict):
                return respuesta_local(c["datos"], c["fecha"])
            if c["ruta"] == prefijo and isinstance(c["datos"], list):
                reserva = next((r for r in c["datos"] if isinstance(r, dict)
                                and r.get("id_reserva") == int(id_reserva)), None)
                if reserva:
                    return respuesta_local(reserva, c["fecha"])
    for c in coincidencias:
        if c["params"] == params:
            return respuesta_local(c["datos"], c["fecha"])
    if not params and len(coincidencias) == 1 and ruta.rsplit("/", 1)[-1] in {"recursos", "servicios"}:
        c = coincidencias[0]
        return respuesta_local(c["datos"], c["fecha"])
    return faltante()
