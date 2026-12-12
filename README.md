# Turtly Admin

Aplicación de administración de Turtly para propietarios, administradores y trabajadores. Usa Python, Kivy y KivyMD y consume la API FastAPI de Turtly.

## Funciones

- Selección y configuración de establecimientos.
- Gestión de reservas, verificación de códigos de acceso y calendario diario.
- Gestión de recursos, servicios, horarios, bloqueos y personal.
- Notificaciones de reservas y diagnóstico de telemetría desde Perfil.

Las funciones disponibles dependen del rol y del establecimiento seleccionado. La API valida las operaciones y mantiene las reservas y la disponibilidad.

## Ejecutar en Windows

Con Python 3.14 instalado, abre PowerShell en este repositorio:

```powershell
py -3.14 -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements.txt
& ./.venv/Scripts/python.exe main.py
```

La dirección de la API se configura en `config/api_config.py`. Para probar la aplicación usa un backend y una cuenta de desarrollo.

## Android

La rama `android-test` ejecuta el workflow **Compilar Turtly Admin para Android**. Cuando finaliza, GitHub Actions ofrece un APK de depuración para ARM64 y los logs de compilación. La configuración está en `buildozer.spec` y las herramientas de preparación y verificación, en `android_build/`.

## Pruebas

```powershell
& ./.venv/Scripts/python.exe -m unittest discover -s tests
```
