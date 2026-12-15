import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from requests import Response
from requests.exceptions import ConnectionError, ReadTimeout, SSLError

from services.archivo_privado import ArchivoPrivado
from services.sesion_offline import SesionOffline, ahora


def respuesta(codigo, datos):
    salida = Response()
    salida.status_code = codigo
    salida._content = json.dumps(datos).encode()
    return salida


class OfflineTest(unittest.TestCase):
    def setUp(self):
        carpeta = TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz = Path(carpeta.name)
        self.token = None
        mocks = (
            patch("services.sesion.guardar_token", lambda token: setattr(self, "token", token)),
            patch("services.sesion.recuperar_token", lambda: self.token),
            patch("services.sesion.eliminar_token", lambda: setattr(self, "token", None)),
            patch("services.api_client.APIClient._enviar", side_effect=self.servidor),
        )
        for mock in mocks:
            mock.start()
            self.addCleanup(mock.stop)
        self.error = None
        self.revocada = False
        self.sesion = self.nueva()
        self.assertEqual(self.sesion.iniciar("cuenta@ejemplo.test", "prueba"), [])

    def nueva(self):
        return SesionOffline(self.raiz, admin=True)

    def servidor(self, metodo, ruta, **kwargs):
        if self.error:
            raise self.error
        if ruta == "/auth/refresh" and self.revocada:
            return respuesta(401, {})
        if ruta in {"/auth/login", "/auth/refresh"}:
            return respuesta(200, {"access_token": "access-ejemplo", "refresh_token": "refresh-ejemplo"})
        if ruta == "/auth/perfil":
            return respuesta(200, {"nombre": "Nombre protegido", "id_usuario": 41})
        if ruta == "/auth/logout":
            return respuesta(204, {})
        return respuesta(200, [])

    def test_reinicio_offline_y_revocacion(self):
        contenido = (self.raiz / "acceso_local.json").read_text(encoding="utf-8")
        self.assertNotIn("Nombre protegido", contenido)
        self.assertNotIn("refresh-ejemplo", contenido)
        self.error = ConnectionError()
        sesion = self.nueva()
        self.assertTrue(sesion.restaurar())
        self.assertTrue(sesion.acceso_local())
        self.assertFalse(sesion.esta_activa())
        self.assertIsNone(sesion.post("/operacion"))
        self.error, self.revocada = None, True
        self.assertTrue(sesion.restaurar())
        self.assertFalse(sesion.acceso_local())
        self.assertIsNone(self.token)

    def test_rechaza_acceso_con_token_distinto_o_fuera_del_plazo(self):
        self.error = ReadTimeout()
        self.token = "otra-sesion"
        sesion = self.nueva()
        sesion.restaurar()
        self.assertFalse(sesion.acceso_local())
        self.token = "refresh-ejemplo"
        self.sesion.marcador.actualizar(lambda d: dict(d, fecha=(ahora() - timedelta(days=5)).isoformat()))
        sesion.restaurar()
        self.assertFalse(sesion.acceso_local())

    def test_tls_no_autoriza_acceso_offline(self):
        self.error = SSLError()
        sesion = self.nueva()
        self.assertTrue(sesion.restaurar())
        self.assertFalse(sesion.acceso_local())

    def test_arranque_abre_consulta_local_en_la_interfaz(self):
        from kivy.app import App
        from main import TurtlyAdminApp
        from services.logging_seguro import cerrar_logging

        self.addCleanup(setattr, App, "_running_app", App.get_running_app())
        app = TurtlyAdminApp()
        app._user_data_dir = str(self.raiz)
        app.root = app.build()
        self.addCleanup(cerrar_logging)
        self.error = ConnectionError()
        errores = app.sesion.restaurar()
        with patch.object(app, "revisar_conexion"):
            app.resultado_restauracion(errores)
        self.assertEqual(app.root.current, "offline")
        self.assertIn("Sin conexión", app.root.current_screen.estado.text)
        self.assertFalse(app.sesion.esta_activa())

    def test_privado_corrupto_se_conserva_y_no_cruza_ambitos(self):
        archivo = ArchivoPrivado(self.raiz, "prueba.json", "cuenta41")
        archivo.actualizar(lambda _: {"dato": "privado"})
        ajeno = ArchivoPrivado(self.raiz, "prueba.json", "cuenta42")
        with self.assertRaises(ValueError):
            ajeno.leer()
        archivo.archivo.ruta.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            archivo.actualizar(lambda _: {})
        self.assertEqual(archivo.archivo.ruta.read_text(encoding="utf-8"), "{")

    def test_cierre_impide_escrituras_tardias(self):
        cache = self.sesion.archivo_cuenta("consultas.json")
        cache.actualizar(lambda _: {"previo": True})
        anterior = cache.archivo.ruta.read_bytes()
        self.sesion.detener()
        with self.assertRaises(ValueError):
            cache.actualizar(lambda _: {"tardio": True})
        self.assertFalse(self.sesion.esta_activa())
        self.assertEqual(cache.archivo.ruta.read_bytes(), anterior)

    def test_cache_admin_acotada_y_revocacion_de_establecimiento(self):
        sitio = "/establecimientos/12/reservas/admin"
        membresia = {"rol": "trabajador", "establecimiento": {"id_establecimiento": 12}}
        self.sesion._registrar_consulta("/auth/mis-establecimientos", None, respuesta(200, [membresia]))
        self.sesion._registrar_consulta(sitio, {"limite": 20}, respuesta(200, [
            {"id_reserva": 39, "usuario": {"nombre": "privado"}, "codigo_acceso": "ABCD", "estado": "Pendiente"},
        ]))
        copia = next(c for c in self.sesion.consultar_copias() if c["ruta"] == sitio)
        self.assertEqual(copia["datos"], [{"id_reserva": 39, "estado": "Pendiente"}])
        self.assertEqual(copia["params"], {"limite": 20})
        self.sesion._registrar_consulta("/auth/mis-establecimientos", None, respuesta(200, []))
        self.assertFalse(any(c["ruta"] == sitio for c in self.sesion.consultar_copias()))
