from functools import lru_cache

from kivy.logger import Logger
from kivy.utils import platform


SERVICIO = "TurtlyAdmin"
CLAVE = "refresh_token"


class ErrorAlmacenamiento(Exception):
    pass


class LlaveroEscritorio:
    def guardar(self, token):
        import keyring
        keyring.set_password(SERVICIO, CLAVE, token)

    def recuperar(self):
        import keyring
        return keyring.get_password(SERVICIO, CLAVE)

    def eliminar(self):
        import keyring
        if self.recuperar() is not None:
            keyring.delete_password(SERVICIO, CLAVE)


@lru_cache(maxsize=1)
def _almacen():
    if platform == "android":
        from services.almacenamiento_android import LlaveroAndroid
        return LlaveroAndroid()
    return LlaveroEscritorio()


def _ejecutar(operacion, *args):
    try:
        return getattr(_almacen(), operacion)(*args)
    except Exception as error:
        Logger.error(f"Sesión: fallo de almacenamiento al {operacion} ({type(error).__name__})")
        raise ErrorAlmacenamiento("No se pudo acceder al almacenamiento seguro.") from None


def guardar_token(token):
    _ejecutar("guardar", token)


def recuperar_token():
    return _ejecutar("recuperar")


def eliminar_token():
    _ejecutar("eliminar")
