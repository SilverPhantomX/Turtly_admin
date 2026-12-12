import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from services.analytics_service import AnaliticaLocal
from services.remote_config import ConfiguracionRemota, EXPERIMENTOS


class RemoteConfigTest(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.empaquetado = self.raiz / "empaquetado.json"
        self.directorio_usuario = self.raiz / "instalacion"
        self.experimento = EXPERIMENTOS["usuario"]
        self.escribir(self.empaquetado)

    def escribir(self, ruta, texto_a="Texto A", texto_b="Texto B", activo=True):
        datos = {self.experimento: {"activo": activo, "A": texto_a, "B": texto_b}}
        ruta.write_text(json.dumps(datos), encoding="utf-8")

    def iniciar(self):
        return ConfiguracionRemota(self.directorio_usuario, self.empaquetado, "usuario")

    def test_recarga_texto_con_la_misma_asignacion_y_preserva_la_copia(self):
        config = self.iniciar()
        sesion = uuid4().hex
        _, variante = config.presentacion(sesion)
        self.assertIn(variante, ("A", "B"))
        self.escribir(config.ruta, "Actualizado A", "Actualizado B")
        config.recargar()
        self.assertEqual(config.presentacion(sesion), (f"Actualizado {variante}", variante))
        self.assertEqual(self.iniciar().presentacion(sesion), config.presentacion(sesion))

    def test_recupera_decodificacion_y_esquema_invalidos_y_archivo_ausente(self):
        config = self.iniciar()
        sesion = uuid4().hex
        valor = config.presentacion(sesion)
        config.ruta.write_bytes(b"{")
        with self.assertLogs("services.remote_config", level="WARNING") as logs:
            config.recargar()
            config.recargar()
        self.assertEqual(len(logs.output), 1)
        self.assertEqual(config.presentacion(sesion), valor)
        self.escribir(config.ruta, texto_a=["valor inválido"])
        with self.assertLogs("services.remote_config", level="WARNING"):
            config.recargar()
        config.ruta.unlink()
        config.recargar()
        self.assertEqual(config.presentacion(sesion), valor)
        self.escribir(config.ruta, activo=False)
        config.recargar()
        self.assertEqual(config.presentacion(sesion), ("CONFIRMAR RESERVA", None))
        self.escribir(config.ruta)
        config.recargar()
        self.assertEqual(config.presentacion(sesion), valor)

    def test_distribuye_variante_entre_sesiones_y_tiene_respaldo(self):
        config = self.iniciar()
        variantes = {config.presentacion(f"{numero:032x}")[1] for numero in range(32)}
        self.assertEqual(variantes, {"A", "B"})
        self.empaquetado.unlink()
        with self.assertLogs("services.remote_config", level="WARNING"):
            sin_config = ConfiguracionRemota(self.raiz / "sin_config", self.empaquetado, "admin")
        self.assertEqual(sin_config.presentacion(uuid4().hex), ("Resumen de reservas", None))

    def test_exposicion_con_campos_cerrados_y_una_por_sesion(self):
        for aplicacion in EXPERIMENTOS:
            with self.subTest(aplicacion=aplicacion):
                analitica = AnaliticaLocal(self.raiz / aplicacion, aplicacion)
                analitica.registrar_variante("A")
                analitica.iniciar_sesion()
                analitica.registrar_variante(None)
                analitica.registrar_variante("texto privado")
                analitica.registrar_variante("B")
                analitica.registrar_variante("B")
                analitica.registrar_variante("A")
                analitica.cerrar()
                inicio, exposicion = analitica.archivo.leer([])
                self.assertEqual(inicio["sesion_id"], exposicion["sesion_id"])
                self.assertEqual(exposicion, {
                    "evento": "variante_mostrada",
                    "aplicacion": aplicacion,
                    "sesion_id": inicio["sesion_id"],
                    "fecha": exposicion["fecha"],
                    "experimento": EXPERIMENTOS[aplicacion],
                    "variante": "B",
                })
