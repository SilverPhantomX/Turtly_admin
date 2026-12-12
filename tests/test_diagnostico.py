import json
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from requests import Response
from requests.exceptions import Timeout

from services.analytics_service import AnaliticaLocal
from services.api_client import APIClient
from services.diagnostico_service import Diagnostico, NOMBRE_EXPORTACION
from services.logging_seguro import (
    PrivacidadImagenes, cerrar_logging, configurar_logging, registrar_error_tarea,
)


class DiagnosticoTest(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.analitica = AnaliticaLocal(self.raiz, "usuario")
        self.addCleanup(self.analitica.cerrar)
        self.diagnostico = Diagnostico(self.raiz, self.analitica)

    def test_lectura_y_exportacion_comparten_la_misma_instantanea_valida(self):
        self.analitica.iniciar_sesion()
        self.analitica.registrar_variante("B")
        originales = self.diagnostico.consultar()
        self.assertEqual([item["evento"] for item in originales], ["sesion_iniciada", "variante_mostrada"])
        self.analitica.archivo.actualizar([], lambda datos: datos + [dict(datos[0], token="privado")])
        instantanea = self.diagnostico.consultar()
        self.assertEqual(instantanea, originales)
        self.analitica.registrar("flujo_reserva_iniciado")
        ruta = self.diagnostico.exportar_local(instantanea + [dict(instantanea[0], correo="privado")])
        self.assertEqual(ruta, self.raiz / "exportaciones" / NOMBRE_EXPORTACION)
        self.assertEqual(json.loads(ruta.read_text(encoding="utf-8")), originales)
        self.assertEqual(json.loads(self.diagnostico.serializar(instantanea)), originales)
        self.assertEqual(len(self.diagnostico.consultar()), 3)
        self.assertNotIn("privado", ruta.read_text(encoding="utf-8"))

    def test_sin_eventos_con_json_corrupto_y_fallo_al_exportar(self):
        self.assertEqual(self.diagnostico.consultar(), [])
        with self.assertRaises(ValueError):
            self.diagnostico.exportar_local([])
        self.assertFalse(self.diagnostico.exportacion.ruta.exists())
        self.analitica.archivo.ruta.write_text("{", encoding="utf-8")
        with self.assertLogs("services.persistencia_local", level="WARNING"), self.assertRaises(ValueError):
            self.diagnostico.consultar()
        self.analitica.archivo.ruta.write_text("[]", encoding="utf-8")
        self.analitica.iniciar_sesion()
        anterior = self.diagnostico.consultar()
        ruta = self.diagnostico.exportar_local(anterior)
        self.analitica.registrar_variante("A")
        posterior = self.diagnostico.consultar()
        with patch("services.persistencia_local.os.replace", side_effect=OSError("privado")):
            with self.assertLogs("services.persistencia_local", level="WARNING"), self.assertRaises(OSError):
                self.diagnostico.exportar_local(posterior)
        self.assertEqual(json.loads(ruta.read_text(encoding="utf-8")), anterior)

    def test_log_operativo_filtra_parametros_cuerpos_y_excepciones(self):
        configurar_logging(self.raiz)
        self.addCleanup(cerrar_logging)
        respuesta = Response()
        respuesta.status_code = 403
        respuesta._content = b"respuesta-privada"
        cliente = APIClient()
        with patch("services.api_client.requests.request", return_value=respuesta):
            cliente.get("/establecimientos/id-privado?correo=privado", headers={"Authorization": "privado"})
        with patch("services.api_client.requests.request", side_effect=Timeout("url-privada")):
            with self.assertRaises(Timeout):
                cliente.get("/ruta-privada/identificador")
        registrar_error_tarea(ValueError("mensaje-privado"))
        registro = (self.raiz / "logs" / "turtly.log").read_text(encoding="utf-8")
        self.assertIn("area=establecimientos estado=403", registro)
        self.assertIn("area=otra error=tiempo_agotado", registro)
        self.assertIn("error=datos_invalidos", registro)
        self.assertNotIn("privad", registro)

    def test_error_de_imagen_sin_url_ni_traza(self):
        registro = logging.LogRecord(
            "kivy", logging.ERROR, "", 1, "Loader: Failed to load image <%s>",
            ("https://ejemplo.invalid/token-privado",), (ValueError, ValueError("privado"), None),
        )
        self.assertTrue(PrivacidadImagenes().filter(registro))
        self.assertEqual(registro.getMessage(), "Imágenes: no se pudo cargar un recurso")
        self.assertIsNone(registro.exc_info)
