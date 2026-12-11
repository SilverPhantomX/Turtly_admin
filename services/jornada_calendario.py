"""Proyecta los tramos de la API sobre minutos reales de una jornada local."""
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone


@dataclass
class Tramo:
    inicio: float
    fin: float
    titulo: str
    estado: str = ""
    historico: bool = False
    carril: int = 0
    carriles: int = 1
    id_reserva: int | None = None
    otro_servicio: bool = False


def instantes_locales(hora, zona):
    instantes = {
        hora.replace(tzinfo=zona, fold=fold).astimezone(timezone.utc)
        for fold in (0, 1)
    }
    return sorted(
        instante for instante in instantes
        if instante.astimezone(zona).replace(tzinfo=None) == hora
    )


class EjeJornada:
    def __init__(self, fecha, zona, intervalo):
        if intervalo <= 0:
            raise ValueError("El intervalo de reserva debe ser positivo.")
        self.fecha = fecha
        self.zona = zona
        self.intervalo = timedelta(minutes=intervalo)
        self.medianoche = datetime.combine(fecha, time.min)
        self.siguiente_medianoche = self.medianoche + timedelta(days=1)
        self.inicio = self.medianoche.replace(tzinfo=zona).astimezone(timezone.utc)
        self.fin = self.siguiente_medianoche.replace(tzinfo=zona).astimezone(timezone.utc)
        self.duracion = self.minutos(self.fin)

    def minutos(self, instante):
        return (instante - self.inicio).total_seconds() / 60

    def recortar(self, inicio, fin):
        desde = max(self.inicio, inicio)
        hasta = min(self.fin, fin)
        if desde < hasta:
            return self.minutos(desde), self.minutos(hasta)
        return None

    def horas(self):
        marcas = []
        for hora in range(24):
            local = self.medianoche + timedelta(hours=hora)
            instantes = instantes_locales(local, self.zona)
            for instante in instantes:
                if self.inicio <= instante < self.fin:
                    formato = "%H:%M %z" if len(instantes) > 1 else "%H:%M"
                    marcas.append((self.minutos(instante), instante.astimezone(self.zona).strftime(formato)))
        marcas.append((self.duracion, "24:00"))
        return sorted(marcas)

    def horarios(self, horarios, id_recurso):
        segmentos, marcas = [], set()
        for horario in horarios:
            if horario["id_recurso"] != id_recurso or horario["dia_semana"] != self.fecha.isoweekday():
                continue
            apertura = datetime.combine(self.fecha, time.fromisoformat(horario["hora_apertura"]))
            cierre = datetime.combine(self.fecha, time.fromisoformat(horario["hora_cierre"]))
            # Los horarios describen horas de pared. Cada minuto local válido
            # aporta su tramo real, incluso si esa hora ocurre dos veces.
            cursor = apertura
            while cursor < cierre:
                proximo = min(cierre, cursor.replace(second=0, microsecond=0) + timedelta(minutes=1))
                for inicio in instantes_locales(cursor, self.zona):
                    tramo = self.recortar(inicio, inicio + (proximo - cursor))
                    if tramo is not None:
                        segmentos.append(tramo)
                cursor = proximo
            # Los intervalos de inicio se cuentan desde cada apertura,
            # igual que en el cálculo de disponibilidad de la API.
            cursor = apertura
            while cursor < cierre:
                instantes = instantes_locales(cursor, self.zona)
                if len(instantes) == 1 and self.inicio <= instantes[0] < self.fin:
                    marcas.add(self.minutos(instantes[0]))
                cursor += self.intervalo
        franjas = []
        for inicio, fin in sorted(segmentos):
            if franjas and inicio <= franjas[-1][1]:
                franjas[-1] = (franjas[-1][0], max(fin, franjas[-1][1]))
            else:
                franjas.append((inicio, fin))
        return franjas, sorted(marcas)

    def ocupacion(self, reservas, bloqueos, id_recurso, ahora, id_servicio=None):
        tramos = []
        for reserva in reservas:
            if reserva["id_recurso"] != id_recurso:
                continue
            inicio = datetime.fromisoformat(reserva["fecha_inicio"]).astimezone(timezone.utc)
            fin = datetime.fromisoformat(reserva["fecha_termino"]).astimezone(timezone.utc)
            posiciones = self.recortar(inicio, fin)
            if posiciones is None:
                continue
            estado = reserva["estado"]
            expiracion = reserva.get("fecha_expiracion")
            vigente = inicio > ahora and (not expiracion or datetime.fromisoformat(expiracion) > ahora)
            historico = estado != "Confirmada" and (estado != "Pendiente" or not vigente)
            otro_servicio = id_servicio is not None and reserva["id_servicio"] != id_servicio
            if historico and otro_servicio:
                continue
            if estado == "Pendiente" and not vigente:
                estado = "Pendiente vencida"
            titulo = f"Reserva #{reserva['id_reserva']} · {reserva['servicio']['nombre']}"
            tramos.append(Tramo(
                *posiciones, titulo, estado, historico,
                id_reserva=reserva["id_reserva"], otro_servicio=otro_servicio,
            ))
        for bloqueo in bloqueos:
            if bloqueo["id_recurso"] not in (None, id_recurso):
                continue
            inicio = datetime.fromisoformat(bloqueo["fecha_inicio"]).astimezone(timezone.utc)
            fin = datetime.fromisoformat(bloqueo["fecha_termino"]).astimezone(timezone.utc)
            posiciones = self.recortar(inicio, fin)
            if posiciones is not None:
                titulo = "Bloqueo general" if bloqueo["id_recurso"] is None else "Bloqueo de recurso"
                tramos.append(Tramo(*posiciones, titulo))

        finales, grupo = [], []
        tramos.sort(key=lambda tramo: (tramo.inicio, tramo.historico, tramo.fin))
        for tramo in tramos:
            if finales and max(finales) <= tramo.inicio:
                for anterior in grupo:
                    anterior.carriles = len(finales)
                finales.clear()
                grupo.clear()
            grupo.append(tramo)
            for indice, fin in enumerate(finales):
                if fin <= tramo.inicio:
                    finales[indice] = tramo.fin
                    tramo.carril = indice
                    break
            else:
                tramo.carril = len(finales)
                finales.append(tramo.fin)
        for anterior in grupo:
            anterior.carriles = len(finales)
        return tramos
