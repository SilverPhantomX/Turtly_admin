from kivy.utils import get_color_from_hex
from services.fechas import fecha_local, zona_iana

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
    return zona_iana((reserva.get("establecimiento") or {}).get("zona_horaria"))


def fecha_reserva(valor, zona):
    return fecha_local(valor, zona)


def horario_reserva(reserva):
    zona = zona_reserva(reserva)
    try:
        inicio = fecha_reserva(reserva.get("fecha_inicio"), zona)
        termino = fecha_reserva(reserva.get("fecha_termino"), zona)
    except ValueError:
        return "Horario no disponible"
    if inicio.date() != termino.date():
        return f"{inicio:%d/%m/%Y %H:%M} – {termino:%d/%m/%Y %H:%M}"
    return f"{inicio:%d/%m/%Y}  ·  {inicio:%H:%M} – {termino:%H:%M}"
