from datetime import date, datetime, timezone
from unittest import TestCase
from zoneinfo import ZoneInfo

from services.jornada_calendario import EjeJornada


class TestEjeJornada(TestCase):
    def test_filtro_servicio_conserva_ocupacion_activa_de_otros_servicios(self):
        eje = EjeJornada(date(2025, 5, 1), ZoneInfo("UTC"), 15)
        base = {
            "servicio": {"nombre": "Sala"}, "id_recurso": 3,
            "fecha_inicio": "2025-05-01T12:00:00Z", "fecha_termino": "2025-05-01T13:00:00Z",
        }
        reservas = [
            {**base, "id_reserva": 1, "id_servicio": 1, "estado": "Cancelada"},
            {**base, "id_reserva": 2, "id_servicio": 2, "estado": "Confirmada"},
            {**base, "id_reserva": 3, "id_servicio": 2, "estado": "Cancelada"},
        ]
        ahora = datetime(2025, 5, 1, tzinfo=timezone.utc)
        tramos = eje.ocupacion(reservas, [], 3, ahora, id_servicio=1)
        self.assertEqual(
            [(tramo.id_reserva, tramo.otro_servicio, tramo.historico) for tramo in tramos],
            [(2, True, False), (1, False, True)],
        )

    def test_salto_de_hora(self):
        eje = EjeJornada(date(2025, 3, 9), ZoneInfo("America/New_York"), 25)
        self.assertEqual(eje.duracion, 23 * 60)
        self.assertNotIn("02:00", dict(eje.horas()).values())
        horarios = [{"id_recurso": 3, "dia_semana": 7, "hora_apertura": "01:10", "hora_cierre": "04:00"}]
        franjas, marcas = eje.horarios(horarios, 3)
        self.assertEqual(franjas, [(70, 180)])
        self.assertEqual(marcas, [70, 95, 135, 160])

    def test_hora_repetida_y_carriles(self):
        eje = EjeJornada(date(2025, 11, 2), ZoneInfo("America/New_York"), 20)
        self.assertEqual(eje.duracion, 25 * 60)
        marcas_horarias = dict(eje.horas())
        self.assertEqual(marcas_horarias[60], "01:00 -0400")
        self.assertEqual(marcas_horarias[120], "01:00 -0500")
        horarios = [{"id_recurso": 3, "dia_semana": 7, "hora_apertura": "01:15", "hora_cierre": "01:45"}]
        self.assertEqual(eje.horarios(horarios, 3), ([(75, 105), (135, 165)], []))

        reservas = [{
            "id_reserva": 7, "servicio": {"nombre": "Sala"}, "id_recurso": 3, "estado": "Cancelada",
            "fecha_inicio": "2025-11-02T03:30:00Z", "fecha_termino": "2025-11-02T05:00:00Z",
        }]
        bloqueos = [
            {"id_recurso": None, "fecha_inicio": "2025-11-02T04:30:00Z", "fecha_termino": "2025-11-02T05:30:00Z"},
            {"id_recurso": 3, "fecha_inicio": "2025-11-02T06:00:00Z", "fecha_termino": "2025-11-02T06:15:00Z"},
            {"id_recurso": 4, "fecha_inicio": "2025-11-02T04:00:00Z", "fecha_termino": "2025-11-02T05:00:00Z"},
        ]
        tramos = eje.ocupacion(reservas, bloqueos, 3, datetime(2025, 11, 2, tzinfo=timezone.utc))
        self.assertEqual(
            [(t.inicio, t.fin, t.historico, t.carril, t.carriles) for t in tramos],
            [(0, 60, True, 0, 2), (30, 90, False, 1, 2), (120, 135, False, 0, 1)],
        )
