"""Miniaturas protegidas por cuenta para el selector de establecimientos."""
import base64
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO

from PIL import Image
import requests

ARCHIVO = "portadas.json"
LIMITE_BYTES = 2_000_000
LIMITE_PORTADAS = 25


def miniatura(url):
    with requests.get(url, timeout=(4, 5), stream=True) as respuesta:
        respuesta.raise_for_status()
        if not respuesta.headers.get("Content-Type", "").lower().startswith("image/"):
            return None
        datos = bytearray()
        for trozo in respuesta.iter_content(32_768):
            datos.extend(trozo)
            if len(datos) > LIMITE_BYTES:
                return None
    with Image.open(BytesIO(datos), formats=("JPEG", "PNG", "WEBP")) as imagen:
        if imagen.width * imagen.height > 12_000_000:
            return None
        imagen.thumbnail((256, 256))
        salida = BytesIO()
        imagen.convert("RGB").save(salida, format="JPEG", quality=78)
        return salida.getvalue()


def portada_guardada(sesion, sitio, consultar_url):
    cuenta = sesion.identidad
    clave = str(sitio)
    url = None
    try:
        if cuenta is None:
            return None
        archivo = sesion.archivo_cuenta(ARCHIVO)
        registro = archivo.leer().get(clave, {})
        if sesion.acceso_local():
            return _recuperar(sesion, cuenta, registro)
        if not sesion.esta_activa():
            return None
        url = consultar_url()
        if not url:
            return None
        huella = sha256(url.encode()).hexdigest()
        if registro.get("huella") == huella:
            previa = _recuperar(sesion, cuenta, registro)
            if previa:
                return previa
        imagen = miniatura(url)
        if imagen is None:
            return url
        datos = {"huella": huella, "imagen": base64.b64encode(imagen).decode("ascii"),
                 "fecha": datetime.now(timezone.utc).isoformat()}

        def guardar(anteriores):
            anteriores.pop(clave, None)
            anteriores[clave] = datos
            return dict(list(anteriores.items())[-LIMITE_PORTADAS:])

        with sesion._lock:
            if sesion.identidad == cuenta and sesion.esta_activa():
                archivo.actualizar(guardar)
                return imagen
    except (ValueError, OSError, TypeError, Image.DecompressionBombError, requests.RequestException):
        if sesion.identidad == cuenta and sesion.esta_activa():
            return url
    return None


def _recuperar(sesion, cuenta, registro):
    if sesion.identidad != cuenta or not (sesion.acceso_local() or sesion.esta_activa()):
        return None
    fecha = datetime.fromisoformat(registro["fecha"]) if registro.get("fecha") else None
    if fecha and datetime.now(timezone.utc) - fecha < sesion.vigencia:
        return base64.b64decode(registro["imagen"], validate=True)
    return None
