"""Comprueba el contenido real del APK generado, incluidas sus dos cargas tar."""
from configparser import ConfigParser
from io import BytesIO
from pathlib import Path
import re
from subprocess import check_output
import sys
import tarfile
from zipfile import ZipFile


def exigir(condicion, mensaje):
    if not condicion:
        raise SystemExit(mensaje)


def verificar_orientacion(manifiesto, configuracion):
    orientaciones = {
        "portrait": ("portrait", "0x0*1"),
        "all": ("unspecified", "0xffffffff"),
    }
    exigir(configuracion in orientaciones, f"Orientación sin verificación: {configuracion}")
    nombre, valor = orientaciones[configuracion]
    patron = rf'screenOrientation[^\n]*(?:Raw: "{nombre}"|{valor})[ \t]*$'
    exigir(re.search(patron, manifiesto, re.M), f"Se esperaba screenOrientation={nombre}.")


def verificar(apk, aapt):
    spec = ConfigParser()
    spec.read(Path(__file__).resolve().parents[1] / "buildozer.spec")
    app = spec["app"]
    paquete = f"{app['package.domain']}.{app['package.name']}"
    badging = check_output([aapt, "dump", "badging", str(apk)], text=True)
    for dato in (
        f"package: name='{paquete}'", f"versionName='{app['version']}'",
        f"versionCode='{app['android.numeric_version']}'",
        f"sdkVersion:'{app['android.minapi']}'", f"targetSdkVersion:'{app['android.api']}'",
        "native-code: 'arm64-v8a'", "application-debuggable",
    ):
        exigir(dato in badging, f"No se encontró en el APK: {dato}")
    permisos = set(re.findall(r"uses-permission: name='([^']+)'", badging))
    esperados = {"android.permission." + p for p in app["android.permissions"].split(",")}
    exigir(permisos == esperados, f"Permisos inesperados: {permisos ^ esperados}")
    manifiesto = check_output([aapt, "dump", "xmltree", str(apk), "AndroidManifest.xml"], text=True)
    exigir(re.search(r"allowBackup.*0x0\s*$", manifiesto, re.M), "Se esperaba allowBackup=false")
    exigir("networkSecurityConfig" in manifiesto, "Falta la política de red Android.")
    verificar_orientacion(manifiesto, app["orientation"])

    with ZipFile(apk) as archivo:
        lib = "lib/arm64-v8a/"
        for ruta in ("libpython3.14.so", "libpybundle.so", "libSDL2.so"):
            exigir(lib + ruta in archivo.namelist(), f"Falta {ruta}")
        with archivo.open(lib + "libpybundle.so") as carga, tarfile.open(fileobj=carga, mode="r|*") as paquete_python:
            modulos = set()
            biblioteca = set()
            for miembro in paquete_python:
                modulos.add(miembro.name)
                if miembro.name.endswith("stdlib.zip"):
                    with ZipFile(BytesIO(paquete_python.extractfile(miembro).read())) as stdlib:
                        biblioteca = set(stdlib.namelist())
        exigir("encodings/__init__.pyc" in biblioteca or "encodings/__init__.py" in biblioteca,
               "La biblioteca estándar carece de encodings.")
        for zona in ("America/Santiago", "America/New_York", "Europe/Madrid", "UTC"):
            exigir(any(ruta.endswith(f"tzdata/zoneinfo/{zona}") for ruta in modulos), f"Falta tzdata para {zona}")
        for paquete in ("jnius", "android", "kivy", "kivymd", "cairo", "materialyoucolor", "requests"):
            exigir(any(f"site-packages/{paquete}/" in ruta for ruta in modulos), f"Falta {paquete}")
        with archivo.open("assets/private.tar") as carga, tarfile.open(fileobj=carga, mode="r|*") as recursos:
            nombres = {m.name.removeprefix("./") for m in recursos}
        for ruta in ("assets/logo.png", "assets/logo_blanco.png"):
            exigir(ruta in nombres, f"Falta {ruta}")
        exigir(bool({"main.py", "main.pyc"} & nombres), "Falta la entrada Python de Turtly Admin.")
        for ruta in nombres:
            partes = Path(ruta).parts
            exigir(not set(partes) & {".env", ".git", ".github", "tests", ".venv", "android_build"}
                   and not ruta.endswith((".pem", ".key", ".jks", ".keystore", ".p12", ".pfx")),
                   f"El APK contiene un archivo excluido: {ruta}")
    print("APK verificado: manifiesto, ARM64, Python 3.14, encodings, zonas IANA y recursos.")


if __name__ == "__main__":
    verificar(Path(sys.argv[1]), sys.argv[2])
