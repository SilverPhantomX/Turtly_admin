import base64
from threading import RLock
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

from services.almacenamiento_android import LlaveroAndroid
from services.almacenamiento_seguro import ErrorAlmacenamiento
from services.api_client import TransporteAndroid
from services.sesion import Sesion


class TestTransporteAndroid(TestCase):
    @patch("services.api_client._depuracion_android", return_value=True)
    @patch.object(requests.Session, "send")
    def test_http_solo_en_debug_y_al_destino_configurado(self, enviar, debug):
        with TransporteAndroid() as transporte:
            destino = requests.Request("GET", "http://18.189.23.231/health/db").prepare()
            transporte.send(destino)
            enviar.assert_called_once_with(destino)
            for url in ("http://example.com/", "http://18.189.23.231:8080/"):
                with self.assertRaises(requests.exceptions.InvalidURL):
                    transporte.send(requests.Request("GET", url).prepare())
            debug.return_value = False
            with self.assertRaises(requests.exceptions.InvalidURL):
                transporte.send(destino)
            seguro = requests.Request("GET", "https://example.com/").prepare()
            transporte.send(seguro)
            enviar.assert_called_with(seguro)


class TestAlmacenamientoAndroid(TestCase):
    def setUp(self):
        self.almacen = LlaveroAndroid.__new__(LlaveroAndroid)
        self.almacen.lock = RLock()
        self.almacen.preferencias = Mock()
        self.editor = self.almacen.preferencias.edit.return_value
        self.editor.putString.return_value = self.editor
        self.editor.remove.return_value = self.editor
        self.editor.commit.return_value = True
        self.almacen.JavaException = type("JavaException", (Exception,), {})
        self.almacen.Cipher = Mock(ENCRYPT_MODE=1, DECRYPT_MODE=2)
        self.almacen.GCM = Mock()
        self.almacen._clave = Mock(return_value=object())

    def test_persiste_iv_y_cifrado_y_recupera_token(self):
        cifrador = self.almacen.Cipher.getInstance.return_value
        cifrador.getIV.return_value = list(range(12))
        cifrado = bytes(range(16, 40))
        cifrador.doFinal.side_effect = [list(cifrado), list(b"token-de-prueba")]
        self.almacen.guardar("token-de-prueba")
        nombre, guardado = self.editor.putString.call_args.args
        self.assertEqual(nombre, self.almacen.CLAVE_PREFERENCIA)
        self.assertEqual(base64.b64decode(guardado), bytes(range(12)) + cifrado)
        self.almacen.preferencias.getString.return_value = guardado
        self.assertEqual(self.almacen.recuperar(), "token-de-prueba")
        self.almacen.GCM.assert_called_once_with(128, bytearray(range(12)))

    def test_descarta_archivo_si_la_clave_no_existe(self):
        self.almacen.preferencias.getString.return_value = base64.b64encode(bytes(30)).decode()
        self.almacen._clave.return_value = None
        self.assertIsNone(self.almacen.recuperar())
        self.editor.remove.assert_called_once_with(self.almacen.CLAVE_PREFERENCIA)


class TestSesion(TestCase):
    @patch("services.sesion.eliminar_token")
    @patch("services.sesion.guardar_token", side_effect=ErrorAlmacenamiento())
    def test_fallo_de_persistencia_en_renovacion_descarta_sesion(self, guardar, eliminar):
        sesion = Sesion()
        sesion.api = Mock()
        sesion.api.post.return_value = Mock(status_code=200)
        sesion.api.post.return_value.json.return_value = {"access_token": "nuevo", "refresh_token": "rotado"}
        sesion.usuario = {"id_usuario": 7}
        sesion.access_token = "anterior"
        sesion.refresh_token = "viejo"
        self.assertTrue(sesion.renovar())
        guardar.assert_called_once_with("rotado")
        eliminar.assert_called_once()
        sesion.api.post.assert_called_with("/auth/logout", headers={"Authorization": "Bearer nuevo"})
        self.assertFalse(sesion.esta_activa())
        self.assertIsNone(sesion.refresh_token)
