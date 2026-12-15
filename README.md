<p align="center">
  <img src="assets/logo.png" alt="Logo de Turtly" width="112">
</p>

# Turtly Admin

![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Kivy 2.3.2](https://img.shields.io/badge/Kivy-2.3.2-343434)
![KivyMD 2.0.0](https://img.shields.io/badge/KivyMD-2.0.0-009688)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![Android ARM64](https://img.shields.io/badge/Android-ARM64-3DDC84?logo=android&logoColor=white)

Aplicación de Turtly para propietarios, administradores y trabajadores que gestionan uno o varios establecimientos. Las operaciones disponibles dependen de la membresía activa, el rol y los permisos que valida la API.

## Funcionalidades

| Área | Funcionalidad |
| --- | --- |
| Inicio y agenda | Consultar el resumen y las próximas reservas. Ver el calendario diario con reservas, horarios y bloqueos en la zona horaria del establecimiento. |
| Reservas | Filtrar el listado, consultar detalles, confirmar o rechazar pendientes, cancelar, finalizar, marcar inasistencia y verificar códigos de acceso según el estado y los permisos. |
| Establecimientos | Crear, seleccionar y editar establecimientos. Gestionar configuración, publicación e imágenes. |
| Oferta y horarios | Gestionar recursos, servicios, asociaciones, horarios y bloqueos. |
| Personal | Consultar roles y estados, incorporar por correo, cambiar entre trabajador y administrador y desactivar o reactivar membresías según los permisos. |
| Notificaciones | Consultar alertas de reservas desde la campana. La app actualiza el contador por sondeo mientras está activa y permite marcar avisos como leídos. |

## Arquitectura y estructura

Python, Kivy y KivyMD implementan la interfaz. El cliente HTTP usa Requests para comunicarse con FastAPI. El backend conserva el estado central de las reservas en PostgreSQL. Los servicios de la aplicación coordinan la sesión y las copias locales.

```mermaid
flowchart LR
    V["Vistas KivyMD"] --> S["Servicios de Turtly"]
    S --> A["API FastAPI"]
    A --> P[("PostgreSQL")]
    S --> L[("JSON en user_data_dir")]
    S --> C["Almacén seguro del sistema"]
```

| Ruta | Responsabilidad |
| --- | --- |
| [`main.py`](main.py) | Punto de entrada, navegación y ciclo de vida. |
| [`views/`](views/) | Pantallas y componentes de interfaz. |
| [`services/`](services/) | Cliente HTTP, sesión, persistencia, caché, telemetría y lógica de cada flujo. |
| [`config/`](config/) | Dirección de la API y tiempo de espera. |
| [`assets/`](assets/) y [`data/`](data/) | Logotipos y configuración de presentación empaquetada. |
| [`android_build/`](android_build/) y [`buildozer.spec`](buildozer.spec) | Preparación, empaquetado y verificación de Android. |
| [`tests/`](tests/) | Pruebas automatizadas. |

## Instalación y ejecución en Windows

Necesitas Windows con interfaz gráfica, Python **3.14** con el lanzador `py` y acceso a una instancia de desarrollo de la API para el primer inicio de sesión y los flujos en línea. Ejecuta en PowerShell desde la raíz del repositorio:

```powershell
py -3.14 -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements.txt
& ./.venv/Scripts/python.exe main.py
```

En [`config/api_config.py`](config/api_config.py), configura `API_URL` con la URL base de FastAPI y `API_TIMEOUT` con el tiempo de espera en segundos, si necesitas ajustarlo. Usa una instancia de desarrollo para probar operaciones que escriben datos. En Android, usa HTTPS. La excepción HTTP del APK de depuración está acotada por el cliente y la configuración de seguridad incluida en la compilación.

## Offline First

1. Inicia sesión en línea y selecciona un establecimiento con una membresía activa. Las consultas compatibles guardan copias para esa cuenta y origen de API.
2. Ante una pérdida de conexión, la franja **Sin conexión · Solo lectura** indica el acceso a copias guardadas. Según lo consultado previamente, se pueden revisar el resumen, las reservas y sus detalles, las jornadas del calendario y datos de gestión como recursos, servicios, horarios y bloqueos. Las vistas indican cuando falta una copia.
3. Las mutaciones administrativas, la verificación de códigos y la administración del personal requieren conexión y permisos vigentes. El modo offline de Admin es de solo lectura.
4. Al recuperar la conexión se valida la sesión y se vuelve a consultar la API. El acceso local queda sujeto a su vigencia y al establecimiento previamente guardado.

### Persistencia y sesión

Kivy resuelve `user_data_dir` como `%APPDATA%\turtlyadmin` en Windows y como el directorio privado `files` de la aplicación en Android. Allí se guardan las preferencias, las copias locales y la configuración editable.

Las copias de consultas, la selección del establecimiento y los metadatos de las portadas se conservan por cuenta. El calendario puede reutilizar jornadas previamente guardadas con sus reservas, horarios y bloqueos.

La autenticación y la renovación de sesión se realizan contra la API. El token de acceso se usa en memoria y el token de renovación se guarda mediante `keyring` en Windows y Android Keystore en Android. Los archivos JSON privados se cifran con DPAPI en Windows y con una clave de Android Keystore en Android. La contraseña se usa para autenticar la sesión y se mantiene fuera de la persistencia local.

El acceso offline requiere una sesión validada previamente. Su vigencia máxima es de **8 horas** desde la validación registrada. La variable `TURTLY_OFFLINE_HORAS` permite reducir ese plazo.

### Tolerancia a fallos y logging

Las lecturas compatibles pueden recurrir a una copia cuando la API no está disponible. Los archivos ausentes o ilegibles se gestionan según el servicio con valores de respaldo, acceso restringido o avisos de error. La persistencia usa bloqueo de archivo y reemplazo atómico.

El registro operativo se guarda en `user_data_dir/logs/turtly.log`, con rotación. Contiene categorías de error y estados HTTP mediante campos controlados. Las contraseñas, los tokens y los cuerpos de las solicitudes quedan fuera de ese registro.

## Remote Config y experimento A/B

[`data/remote_config.json`](data/remote_config.json) proporciona los valores iniciales. Para probar cambios sin reiniciar, edita `remote_config.json` dentro de `user_data_dir`. La aplicación relee esa copia periódicamente al mostrar la pantalla Inicio. Si el contenido es inválido, conserva la última configuración válida. La lectura se realiza desde el archivo local.

| Experimento | Cambio visible | Variante A | Variante B |
| --- | --- | --- | --- |
| `titulo_resumen` | el título del resumen | Resumen de reservas | Estado de tus reservas |

`activo` habilita el experimento. La asignación usa el identificador anónimo de sesión y el nombre del experimento. La variante es estable durante esa sesión y se registra una sola exposición cuando se muestra.

## Analítica local

El servicio registra inicios de sesión analítica, exposiciones A/B, aperturas de detalles de reservas y del calendario, activación del modo offline e intentos y resultados de acciones sobre reservas. Los eventos usan fechas ISO 8601 en UTC, un identificador anónimo de sesión y, cuando corresponde, la variante o el identificador que vincula intento y resultado. El esquema admite campos definidos y excluye credenciales y datos personales innecesarios.

| Archivo | Contenido y ubicación |
| --- | --- |
| `analytics_events.json` en Windows | Uso real. Archivo principal en `user_data_dir/analytics_events.json` y copia automática en `data/analytics_events.json` del proyecto. |
| `analytics_events.json` en Android | Uso real. Archivo privado en `user_data_dir/data/analytics_events.json`. |
| `data/analytics_events_test.json` | Sesiones simuladas con mocks, cuando se generan para pruebas. Mantén este archivo separado del historial real y fuera de Git y del árbol usado para compilar. |

La aplicación crea y actualiza el JSON automáticamente desde el primer evento. El historial se conserva al cerrar la sesión o la aplicación. En Android, puedes recuperar el archivo de una APK debug con ADB:

```powershell
cmd /c "adb exec-out run-as org.uct.turtlyadmin cat files/data/analytics_events.json > analytics_events.json"
```

## Compilación para Android

El nombre del lanzador es **Turtly Admin** y su identificador de paquete es `org.uct.turtlyadmin`. El workflow admite una clave de pruebas del equipo cuando está configurada en GitHub. La instalación sobre una versión previa requiere una firma compatible. El APK de depuración se genera para **ARM64**, con API mínima **26** y API objetivo **35**.

### GitHub Actions

Abre el workflow **Compilar Turtly Admin para Android** desde la pestaña **Actions** y ejecútalo en `android-test`. También se dispara al publicar cambios en esa rama. Descarga `Turtly_Admin.apk` desde el artefacto `Turtly-Admin-apk`. Los registros de compilación se publican en `Turtly-Admin-android-logs`. El workflow prepara el entorno y verifica aspectos como el manifiesto, el contenido y la firma. La validación del flujo de uso requiere un dispositivo Android.

### Buildozer local

En Linux, replica el entorno de [`.github/workflows/build.yml`](.github/workflows/build.yml): Ubuntu 24.04, Python 3.12 para las herramientas, Java 17, SDK y Build Tools 35, NDK 28c (`28.2.13676358`) y las dependencias nativas del workflow. El Python empaquetado en la app lo fija [`buildozer.spec`](buildozer.spec). Usa una copia limpia del código y ajusta `android.sdk_path` y `android.ndk_path` a la instalación local.

```bash
python -m pip install 'pip==25.3' 'buildozer==1.6.0' 'Cython==0.29.34' setuptools
export PIP_CONSTRAINT="$PWD/android_build/pip-constraints.txt"
python android_build/prepare.py
buildozer -v android debug
```

Buildozer deja el APK en `bin/`. El workflow aplica el nombre del instalador después de verificarlo.

## Pruebas

Desde PowerShell, con el entorno anterior instalado:

```powershell
& ./.venv/Scripts/python.exe -m unittest discover -s tests -v
```

La suite cubre persistencia, analítica, Remote Config, logging seguro, modo offline, jornada del calendario y componentes de interfaz.

Las pruebas integradas de reservas, personal, calendario y notificaciones usan la interfaz con el backend local y PostgreSQL de pruebas. Con el entorno del backend preparado y la base aislada `turtly_db_test`, ejecuta desde el repositorio del backend:

```powershell
$env:TURTLY_ADMIN_INTEGRACION = '1'
& ./.venv/Scripts/python.exe -m pytest tests/test_admin_app_integracion.py
```

El orquestador usa el entorno virtual de Admin en el repositorio hermano. Si está en otro lugar, indica la ruta a su ejecutable Python con `TURTLY_ADMIN_PYTHON`.
