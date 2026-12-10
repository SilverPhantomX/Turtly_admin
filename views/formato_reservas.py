from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from kivy.utils import get_color_from_hex

from views.estilos import GRIS_ICONO, GUINDA, VERDE


COLORES_ESTADO = {
    "Pendiente": get_color_from_hex("#9A5800"),
    "Confirmada": VERDE,
    "Cancelada": GRIS_ICONO,
    "Finalizada": get_color_from_hex("#136C64"),
    "Rechazada": GUINDA,
    "No asistió": get_color_from_hex("#8A3D19"),
    "Expirada": get_color_from_hex("#67547B"),
}


def zona_reserva(reserva):
    try:
        return ZoneInfo(reserva["establecimiento"]["zona_horaria"])
    except ZoneInfoNotFoundError:
        return None


def fecha_reserva(valor, zona):
    fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    return fecha.astimezone(zona) if zona is not None else fecha


def horario_reserva(reserva):
    zona = zona_reserva(reserva)
    inicio = fecha_reserva(reserva["fecha_inicio"], zona)
    termino = fecha_reserva(reserva["fecha_termino"], zona)
    if zona is None or inicio.utcoffset() != termino.utcoffset():
        return f"{inicio:%d/%m/%Y %H:%M %z} – {termino:%d/%m/%Y %H:%M %z}"
    if inicio.date() != termino.date():
        return f"{inicio:%d/%m/%Y %H:%M} – {termino:%d/%m/%Y %H:%M}"
    return f"{inicio:%d/%m/%Y}  ·  {inicio:%H:%M} – {termino:%H:%M}"
