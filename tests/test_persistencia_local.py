import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from services.analytics_service import AnaliticaLocal
from services.persistencia_local import ArchivoJSON, PreferenciasLocales


class PersistenciaLocalTest(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name) / "user_data_dir"

    def test_preferencia_valida_y_restablece_tras_reiniciar(self):
        opciones = {"solo_proximas": (False, True)}
        preferencias = PreferenciasLocales(self.raiz, opciones)
        self.assertIs(preferencias.obtener("solo_proximas"), False)
        preferencias.guardar("solo_proximas", 1)
        self.assertFalse(self.raiz.exists())
        preferencias.guardar("solo_proximas", True)
        siguiente = PreferenciasLocales(self.raiz, opciones)
        self.assertIs(siguiente.obtener("solo_proximas"), True)
        siguiente.guardar("solo_proximas", False)
        self.assertEqual(json.loads((self.raiz / "preferencias.json").read_text()), {})

    def test_reemplazo_fallido_conserva_json_anterior(self):
        archivo = ArchivoJSON(self.raiz, "preferencias.json")
        archivo.actualizar({}, lambda _: {"solo_proximas": True})
        with patch("services.persistencia_local.os.replace", side_effect=OSError("texto privado")):
            with self.assertLogs("services.persistencia_local", level="WARNING") as logs:
                archivo.actualizar({}, lambda _: {})
        self.assertEqual(archivo.leer({}), {"solo_proximas": True})
        self.assertNotIn("texto privado", " ".join(logs.output))
        self.assertEqual(list(self.raiz.glob("*.tmp")), [])

    def test_escritores_concurrentes_no_pierden_actualizaciones(self):
        def agregar(valor):
            ArchivoJSON(self.raiz, "datos.json").actualizar([], lambda datos: datos + [valor])

        with ThreadPoolExecutor(max_workers=4) as escritor:
            list(escritor.map(agregar, range(16)))
        self.assertCountEqual(ArchivoJSON(self.raiz, "datos.json").leer([]), range(16))

    def test_una_sesion_por_arranque_y_resultado_sin_dobles(self):
        analitica = AnaliticaLocal(self.raiz, "usuario")
        analitica.iniciar_sesion()
        analitica.iniciar_sesion()
        analitica.registrar("flujo_reserva_iniciado")
        intento = analitica.iniciar_intento()
        analitica.terminar_intento(intento, "confirmado")
        analitica.terminar_intento(intento, "confirmado")
        analitica.cerrar()
        siguiente = AnaliticaLocal(self.raiz, "usuario")
        siguiente.iniciar_sesion()
        siguiente.cerrar()
        eventos = siguiente.archivo.leer([])
        self.assertEqual([evento["evento"] for evento in eventos], [
            "sesion_iniciada", "flujo_reserva_iniciado", "intento_reserva",
            "reserva_creada", "sesion_iniciada",
        ])
        self.assertEqual(eventos[2]["intento_id"], eventos[3]["intento_id"])
        self.assertNotEqual(eventos[0]["sesion_id"], eventos[-1]["sesion_id"])
        self.assertTrue(all(siguiente._es_valido(evento) for evento in eventos))

    def test_no_guarda_campos_libres_y_recupera_json_corrupto(self):
        analitica = AnaliticaLocal(self.raiz, "admin")
        self.raiz.mkdir()
        analitica.archivo.ruta.write_bytes(b"\xff malformado")
        with self.assertLogs("services.persistencia_local", level="WARNING"):
            analitica.iniciar_sesion()
            analitica.cerrar()
        anterior = analitica.archivo.leer([])[0]
        analitica.archivo.actualizar([], lambda datos: datos + [dict(anterior, token="dato-privado")])
        siguiente = AnaliticaLocal(self.raiz, "admin")
        siguiente.iniciar_sesion()
        siguiente.registrar("correo privado")
        self.assertIsNone(siguiente.iniciar_intento("motivo privado"))
        intento = siguiente.iniciar_intento("cancelar")
        siguiente.terminar_intento(intento, "detalle privado")
        siguiente.terminar_intento(intento, "sin_permiso")
        siguiente.cerrar()
        eventos = siguiente.archivo.leer([])
        self.assertEqual([evento["evento"] for evento in eventos], [
            "sesion_iniciada", "sesion_iniciada", "intento_accion_reserva", "resultado_accion_reserva",
        ])
        self.assertEqual(eventos[-1]["resultado"], "sin_permiso")
        self.assertNotIn("privado", siguiente.archivo.ruta.read_text())


if __name__ == "__main__":
    unittest.main()
