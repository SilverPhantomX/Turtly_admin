import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from requests import Response
from requests.exceptions import Timeout

from services.api_client import APIClient
from services.logging_seguro import (
    PrivacidadImagenes, cerrar_logging, configurar_logging, registrar_error_tarea,
)


class LoggingSeguroTest(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)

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
