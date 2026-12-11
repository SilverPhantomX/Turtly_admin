# Turtly Admin en Android

## Diagnóstico

La preparación conserva la aplicación, las rutas de la API y el backend actuales. La primera compilación está definida para un APK de depuración ARM64. El identificador es `org.uct.turtlyadmin` y la primera versión Android usa `versionName=0.1.0` y `versionCode=1`.

| Hallazgo | Adaptación |
| --- | --- |
| Las dependencias de escritorio incluyen extensiones nativas de Windows y `keyring`. | Buildozer tiene una lista Android separada. `requirements.txt` sigue siendo el de escritorio. El backend de almacenamiento se selecciona al usarlo. |
| La sesión debe persistir cuando Android termina la actividad o el proceso. | Android Keystore conserva una clave AES no exportable. AES-GCM cifra el refresh token con un IV aleatorio y una etiqueta de autenticación. La app escribe únicamente IV y texto cifrado en preferencias privadas con confirmación de escritura. Una clave perdida o inválida obliga a iniciar sesión de nuevo. Windows sigue usando `keyring`. |
| Los botones, tarjetas y controles de KivyMD pueden ejecutar ripple aunque provengan de KV. El ripple M3 puede crear un FBO al inicializar el widget. | El ajuste de Android se aplica a los comportamientos de ripple rectangular, circular y M3. Incluye menús, switches, casillas, campana y diálogos construidos por KivyMD. La grilla, el stencil de desplazamiento y la aceleración gráfica siguen activos. |
| El backend configurado usa HTTP. Python Requests utiliza sockets y necesita su propia comprobación de cada envío y redirección. | La excepción nativa se compila en la variante debug y se limita a `18.189.23.231`. Requests comprueba también que el APK sea depurable y que el destino sea ese host por el puerto 80. El APK de distribución necesita **HTTPS** antes de usarse con cuentas reales. La validación de certificados sigue activa. La carga de imágenes por URL conserva los formatos y enlaces que maneja Kivy. |
| `zoneinfo` necesita la base IANA incluso cuando Android no ofrece su propio directorio de zonas a Python. | `tzdata` se empaqueta con el APK y se comprueba su presencia para Santiago, Nueva York, Madrid y UTC. De esta forma la aplicación sigue usando la zona de cada establecimiento. |
| El código ya delega las peticiones a hilos y entrega los resultados a Kivy con `Clock`. | Se mantiene el mecanismo y el sondeo en primer plano. Logcat recibe nombres de operaciones, tipos de fallo y líneas de traceback, sin volcar mensajes de excepción, tokens ni cabeceras. Los fallos de carga de imágenes se registran sin incluir la URL. |
| El botón Atrás y el teclado son específicos del sistema. El calendario ya controla la orientación desde el hilo nativo. | Android usa el modo de pantalla `below_target` de Kivy, conecta Atrás con los retornos existentes y conserva la orientación vertical inicial y la restauración al salir del calendario. SDL2 declara los cambios de configuración de orientación y tamaño para mantener la pantalla al rotar. |

## Toolchain fijado

- Python y HostPython 3.14.2, Kivy 2.3.2, KivyMD 2.0.0, SDL2 y ABI `arm64-v8a`.
- Ubuntu 24.04, Python anfitrión 3.12, JDK 17 y Buildozer 1.6.0. El SDK instala API 35 y Build Tools 35.0.0. La API mínima y NDK API son 26. NDK r28c es `28.2.13676358`.
- [python-for-android v2026.05.09](https://github.com/kivy/python-for-android/releases/tag/v2026.05.09) queda fijado al commit `58d21141f17c889bf8585f5665921d72028f8831`. Sus recetas traen Python y HostPython 3.14.2 y recomiendan NDK r28c. La receta de Cairo proviene de esa misma revisión.
- La receta de Kivy parte de 2.3.1 y aplica un parche para `ast.Str`. Kivy 2.3.2 ya lo corrigió. `android_build/prepare.py` omite ese parche duplicado y usa Cython 3.1.6, que admite Python 3.14. Además, limpia el entorno temporal del instalador al recrearlo. El workflow restringe pip a 25.3 para evitar reutilizar componentes incompatibles de pip. [Receta de Kivy](https://github.com/kivy/python-for-android/blob/v2026.05.09/pythonforandroid/recipes/kivy/__init__.py) · [Cambios de Cython 3.1](https://cython.readthedocs.io/en/3.1.x/src/changes.html).

## Compilar y descargar

1. Coloca estos cambios en la rama de pruebas `android-test` con el procedimiento Git del equipo. Un push a esa rama dispara **Compilar Turtly Admin para Android**. El disparo manual `workflow_dispatch` estará disponible cuando GitHub reconozca el workflow en la rama predeterminada. [Documentación de GitHub Actions](https://docs.github.com/actions/using-workflows/events-that-trigger-workflows#workflow_dispatch).
2. Abre **Actions**, entra a la ejecución y descarga **Turtly-Admin-apk**. Si falla, revisa las etapas de la ejecución y **Turtly-Admin-android-logs**.
3. En Ubuntu 24.04 local usa el mismo SDK, NDK, Java y paquetes del workflow. Configura `ANDROID_HOME`, prepara el SDK como en el workflow y ejecuta desde la raíz de Admin.

```bash
python -m pip install 'pip==25.3' 'buildozer==1.6.0' 'Cython==3.1.6' setuptools
export APP_ANDROID_SDK_PATH="$ANDROID_HOME"
export APP_ANDROID_NDK_PATH="$ANDROID_HOME/ndk/28.2.13676358"
export PIP_CONSTRAINT="$PWD/android_build/pip-constraints.txt"
python android_build/prepare.py
buildozer -v android debug
python android_build/verify_apk.py bin/*.apk "$ANDROID_HOME/build-tools/35.0.0/aapt"
```

El workflow comprueba identificador, versión, API, permisos, política de red, copias de seguridad, ABI, bibliotecas nativas, firma y el contenido del runtime, incluidos `stdlib.zip`, `encodings`, las zonas IANA y los logos.

## Firma de pruebas y actualizaciones

La compilación inicial usa la firma debug de Gradle si el equipo todavía no ha configurado una clave. Un runner nuevo puede generar una firma debug diferente e impedir instalar el APK sobre la copia anterior.

Para actualizar conservando datos y sesión, usa un almacén de firma de pruebas persistente bajo control del equipo. Configura en GitHub `ANDROID_TEST_KEYSTORE_BASE64`, `ANDROID_TEST_KEYSTORE_PASSWORD`, `ANDROID_TEST_KEY_ALIAS` y `ANDROID_TEST_KEY_PASSWORD`. El workflow firma con esa clave y verifica el certificado. Conserva una copia protegida fuera del repositorio. Incrementa `android.numeric_version` en las compilaciones que se distribuirán como actualización.

Si la instalación anterior tiene otra firma, Android exige desinstalarla antes de instalar el nuevo APK. La desinstalación elimina los datos de esa copia, incluida la sesión. La firma de producción y la distribución se gestionan por separado.

## Instalar y diagnosticar

```text
adb devices
adb install -r ruta/al/turtlyadmin-debug.apk
adb shell am start -n org.uct.turtlyadmin/org.kivy.android.PythonActivity
adb logcat -v time -s python PythonActivity AndroidRuntime libc DEBUG
```

Si hay un cierre nativo, guarda el fragmento de Logcat con el modelo, API del dispositivo, GPU, versión de APK y pasos para reproducirlo. Si hay un error de sesión, revisa primero el certificado del APK y el estado de la cuenta de pruebas. Al compartir logs, elimina datos de cuentas e identificadores que no hagan falta.

## Lista de comprobación en teléfonos

Usa un entorno o establecimiento de pruebas controlado. Evita modificaciones en datos reales.

1. **Arranque y autenticación.** Instala, arranca en frío, prueba credenciales válidas e inválidas, registro y cierre. Comprueba renovación y sesión restaurada tras cierre forzado y reinicio. Comprueba que un token revocado vuelve a Login.
2. **Pantalla y navegación.** Prueba un teléfono estrecho y uno grande. Comprueba teclado, último campo de los formularios, scroll, Atrás, encabezados, barra inferior y controles con GPU Adreno.
3. **Establecimientos.** Prueba selección, creación y edición, publicación y despublicación, activos e inactivos, configuración e imágenes por URL, incluida una URL inválida.
4. **Configuración operativa.** Recorre recursos, servicios, asociaciones, horarios y bloqueos. Prueba menús, casillas, switches, diálogos y errores recuperables.
5. **Reservas.** Cubre filtros, búsqueda, paginación, detalle, acciones por estado y verificación de código. Comprueba los permisos de los tres roles y el acceso denegado.
6. **Personal.** Lista e incorpora cuentas de prueba, cambia roles y comprueba desactivación y reactivación, incluida una sesión activa que pierde acceso.
7. **Calendario.** Prueba hoy, cambio de fecha, filtros, selección de bloques y retorno del detalle. Gira a horizontal y vuelve a vertical, desplaza ambos ejes y comprueba que se mantienen fecha, filtros y establecimiento. Al salir, verifica la restauración de la orientación anterior.
8. **Notificaciones y perfil.** Crea una reserva de prueba desde el cliente, verifica aviso, contador, bandeja y lectura. Pasa la app a segundo plano y reanúdala. Prueba Perfil y cierre de sesión.
9. **Red y fechas.** Desconecta y reconecta la red, comprueba timeouts y reintentos, y valida horas del establecimiento con una zona diferente de la del dispositivo. Incluye casos que crucen medianoche y cambios de hora.

La compilación y las comprobaciones en un dispositivo físico requieren un APK generado en un entorno Linux compatible.

## Registro de cambios y comprobaciones

- `buildozer.spec` y `.github/workflows/build.yml` fijan las versiones, el identificador y las etapas de compilación, firma de pruebas, comprobación y publicación del artefacto.
- `android_build/prepare.py`, `pip-constraints.txt`, `hook.py`, `application_attributes.xml` y los dos XML de red preparan las recetas y separan las políticas de red debug y de distribución. `verify_apk.py` comprueba el manifiesto y el contenido del artefacto.
- `services/almacenamiento_seguro.py`, `services/almacenamiento_android.py` y `services/sesion.py` seleccionan el almacén por plataforma y manejan los fallos de persistencia con las interfaces existentes.
- `config/api_config.py` y `services/api_client.py` controlan el destino HTTP de depuración. `services/tareas.py`, `views/componentes.py`, `views/imagenes.py` y `views/formulario_imagen.py` agregan diagnóstico de tareas y carga de imágenes.
- `main.py` y `views/compatibilidad_android.py` concentran el ajuste de ripple y FBO, teclado, Atrás y anonimización de errores del cargador de imágenes. `tests/test_compatibilidad_android.py` cubre almacenamiento cifrado simulado, renovación con fallo de escritura y política HTTP.
- La línea base pasó cuatro recorridos integrados en Windows y tres pruebas de calendario. La preparación de recetas se ejecutó contra la revisión fijada y el parche de Cython se comprobó contra el código de Kivy 2.3.2. También se verificaron sintaxis Python, YAML y shell, el icono, los datos IANA y los XML debug y de distribución. La política gráfica de Android se probó en renderizado de escritorio simulado.
- WSL2 no pudo arrancar en este equipo y ADB no está disponible. La compilación, la inspección del contenido de un APK real, Android Keystore y el comportamiento en teléfonos quedan pendientes. La prueba imprescindible incluye abrir y rotar el calendario, tocar controles en un dispositivo Adreno y recuperar la sesión tras terminar el proceso.
