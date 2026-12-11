# Contexto del proyecto Turtly

Necesito que actúes como desarrollador de software y asistente técnico para continuar el desarrollo de Turtly, un proyecto que ya está bastante avanzado.

No quiero comenzar desde cero ni reemplazar la arquitectura existente. Debes analizar los archivos actuales, comprender el funcionamiento y continuar desde el punto de desarrollo indicado.

## 1. Descripción del proyecto

Turtly es una plataforma universal de reservas que permite conectar usuarios con establecimientos que ofrecen servicios reservables.

Originalmente nació como ReservasUCT, una aplicación para reservar salas de la Academia de Artes Musicales de la Universidad Católica de Temuco. Posteriormente evolucionó hacia una plataforma universal que puede utilizarse en restaurantes, centros deportivos, academias, peluquerías y otros establecimientos.

Actualmente es un proyecto universitario, pero existe la posibilidad de convertirlo posteriormente en un producto comercial.

El sistema está dividido en tres proyectos independientes:

- Turtly Usuario: aplicación móvil para clientes.
- Turtly Admin: aplicación móvil para propietarios, administradores y trabajadores.
- Turtly Backend: API REST y base de datos centralizada.

## 2. Objetivo actual

Estamos desarrollando principalmente Turtly Admin.

Las primeras cuatro etapas están implementadas y recientemente unificamos su identidad visual con la aplicación de usuarios.

Ahora debemos comenzar la etapa 5: Gestión de reservas administrativas.

No debes volver a desarrollar funcionalidades que ya existen, salvo que encuentres errores o problemas de integración que sea necesario corregir.

## 3. Arquitectura y tecnologías

### Aplicaciones móviles

- Python.
- Kivy.
- KivyMD 2.0.0, versión de desarrollo.
- Interfaces desarrolladas principalmente mediante Python.
- Arquitectura separada en views, services y config.
- MDScreenManager para la navegación.
- Requests para consumir la API.
- Almacenamiento seguro de credenciales mediante keyring.
- Consultas HTTP ejecutadas en hilos secundarios.
- Interfaz gráfica actualizada desde el hilo principal mediante Clock.
- Resolución de desarrollo aproximada de 400 x 600.
- Compilación futura para Android mediante Buildozer y python-for-android.

### Backend

- FastAPI.
- PostgreSQL.
- SQLAlchemy.
- Pydantic.
- Alembic.
- Autenticación JWT con access token y refresh token.
- Rotación de refresh tokens.
- Control de permisos por roles y membresías.
- Pytest para pruebas automatizadas.

La API es la autoridad sobre las reglas de negocio. Las aplicaciones no deben acceder directamente a PostgreSQL ni duplicar las validaciones críticas del backend.

Actualmente el backend se ejecuta localmente en:

http://127.0.0.1:8000

Redis se considera una mejora opcional, no una dependencia obligatoria.

## 4. Entorno de desarrollo

Trabajo principalmente en Windows con PowerShell y VS Code.

Ubicaciones habituales:

- C:\Users\felip\Desktop\Turtly_Admin
- C:\Users\felip\Desktop\turtly_backend
- C:\Users\felip\Desktop\reservas

Cada proyecto tiene su propio entorno virtual.

Turtly Admin cuenta con un repositorio Git local:

- main: versiones estables.
- develop: desarrollo activo.

Existen respaldos de las etapas anteriores mediante commits y etiquetas, aunque debes comprobar el estado real del repositorio antes de realizar operaciones Git.

No realices pushes, merges, commits ni cambios de rama sin mi autorización.

## 5. Modelo funcional de Turtly

Un establecimiento puede tener:

- Categoría.
- Información general.
- Propietarios, administradores y trabajadores mediante membresías.
- Recursos.
- Servicios.
- Asociaciones entre recursos y servicios.
- Horarios semanales por recurso.
- Bloqueos temporales por recurso o establecimiento completo.
- Configuración de reservas.
- Imágenes.
- Reservas de usuarios.
- Estado activo o inactivo.
- Estado publicado o no publicado.

Los recursos representan elementos reservables, por ejemplo mesas, canchas o salas.

Los servicios representan las actividades que se pueden reservar, incluyendo duración y precio.

Un recurso puede estar asociado a varios servicios, y un servicio puede estar asociado a varios recursos.

La disponibilidad depende de las asociaciones activas, capacidad, horarios, bloqueos, reservas existentes y configuración del establecimiento.

Existen dos modalidades de asignación:

- Manual: el cliente selecciona el recurso.
- Automática: el backend asigna un recurso compatible y disponible.

## 6. Roles administrativos

Actualmente existen tres roles:

- propietario
- administrador
- trabajador

Los permisos dependen de cada operación.

No debes asumir que todos los roles pueden realizar las mismas acciones. Consulta los routers, dependencias y servicios del backend para comprobar los permisos exactos.

El backend debe mantener la validación definitiva de permisos.

## 7. Estructura actual de Turtly Admin

El proyecto contiene, entre otros, los siguientes archivos:

- main.py
- config/api_config.py
- services/api_client.py
- services/sesion.py
- services/tareas.py
- services/almacenamiento_seguro.py
- services/establecimiento_service.py
- services/categoria_service.py
- services/recurso_service.py
- services/servicio_service.py
- services/asociacion_service.py
- services/horario_service.py
- services/bloqueo_service.py
- services/configuracion_service.py
- services/imagen_service.py
- services/reserva_service.py
- views/estilos.py
- views/componentes.py
- views/header.py
- views/barra_navegacion.py

Comprueba los nombres y contenidos reales en el proyecto, porque algunos archivos pudieron cambiar durante el desarrollo.

Las pantallas se registran en main.py mediante MDScreenManager.

La aplicación principal conserva:

- app.sesion
- app.establecimiento_actual

app.establecimiento_actual contiene una membresía completa, no solamente los datos del establecimiento.

Ejemplo:

```python
{
    "id_membresia": 5,
    "rol": "propietario",
    "activo": True,
    "establecimiento": {
        "id_establecimiento": 3,
        "nombre": "catCafe",
        "ciudad": "Temuco",
        "logo_url": None,
        "activo": True,
        "publicado": True
    }
}
```

Para obtener el identificador:

```python
app.establecimiento_actual["establecimiento"]["id_establecimiento"]
```

Para obtener el rol:

```python
app.establecimiento_actual["rol"]
```

No reemplaces esta estructura por otra sin justificarlo.

## 8. Autenticación y consultas asíncronas

Ya existe una clase Sesion que gestiona las solicitudes autenticadas, tokens y renovación de sesión.

Los servicios utilizan métodos como:

```python
sesion.get(endpoint, params=...)
sesion.post(endpoint, datos=...)
sesion.patch(endpoint, datos=...)
```

Reutiliza estos métodos en lugar de implementar clientes HTTP independientes.

La función ejecutar_tarea permite realizar consultas sin bloquear la interfaz:

```python
ejecutar_tarea(
    tarea=funcion,
    al_completar=callback,
    al_error=callback_error
)
```

Utilizamos identificadores de versión de carga para evitar que una respuesta tardía modifique una pantalla que ya no está activa.

Debes conservar este comportamiento y proteger las operaciones contra solicitudes simultáneas o pulsaciones repetidas.

## 9. Identidad visual

Recientemente adaptamos el diseño de Turtly Admin a la identidad visual de Turtly Usuario.

La paleta actual utiliza aproximadamente:

- Principal: #02A88A
- Fondo general: #F5F7FA
- Superficies: #FFFFFF
- Turquesa suave: #E6F6F3
- Bordes: #E3E8EF
- Éxito: #2E7D32

Ya existen archivos de estilos compartidos y logos dentro de assets.

No vuelvas al azul institucional anterior #01568E.

Antes de crear nuevas interfaces revisa views/estilos.py y los componentes existentes, porque estos deben ser la fuente principal de estilos.

La navegación inferior de Turtly Admin tiene cuatro pestañas:

- Inicio.
- Reservas.
- Gestión.
- Perfil.

La barra inferior utiliza fondo blanco, con la opción seleccionada destacada en turquesa.

Las pantallas deben mantener un estilo moderno, limpio, compacto y consistente.

## 10. Consideraciones específicas de KivyMD

Durante el desarrollo encontramos incompatibilidades que debes evitar.

- MDIconButton no admite icon_size en nuestra versión.
- Para personalizar el tamaño se utiliza theme_font_size="Custom" y font_size.
- MDButton no admite ciertas propiedades utilizadas en otras versiones, como padding en nuestro entorno.
- Algunos cambios dinámicos del estilo de los botones provocaron que su texto desapareciera.
- Para botones seleccionables preferimos mantener el estilo y cambiar explícitamente los colores.
- MDCard con adaptive_height produjo errores de inicialización FBO en algunas pantallas.
- Preferimos tarjetas de altura fija cuando corresponda.
- No bloquear el hilo principal realizando solicitudes HTTP.
- Mantener encabezados y navegación inferior fijos, con scroll en el contenido central.
- Evitar dependencias que dificulten la futura compilación de Android.

Verifica las propiedades de los widgets contra la versión realmente instalada.

## 11. Roadmap y estado actual

### Etapa 1: Acceso y establecimientos

Implementada:

- Login.
- Registro.
- Restauración de sesión.
- Selección de establecimientos.
- Creación de establecimientos.
- Dashboard inicial.
- Navegación.
- Perfil.

### Etapa 2: Recursos y servicios

Implementada:

- Listado de recursos.
- Creación y edición.
- Desactivación y reactivación.
- Listado de servicios.
- Creación y edición.
- Desactivación y reactivación.
- Asociaciones entre recursos y servicios.
- Creación masiva de asociaciones.
- Desactivación y reactivación de asociaciones.
- Filtros y buscadores.

### Etapa 3: Horarios y bloqueos

Implementada:

- Horarios semanales por recurso.
- Creación individual y masiva.
- Edición de horarios.
- Desactivación y reactivación.
- Bloqueos individuales.
- Bloqueos generales.
- Desactivación y reactivación de bloqueos.
- Consultas de disponibilidad.

La aplicación utiliza fechas con zona horaria para los bloqueos.

No debemos hardcodear la zona horaria de Chile, porque Turtly es una plataforma universal.

### Etapa 4: Configuración del establecimiento

Implementada:

- Información general.
- Edición de información.
- Reglas de reservas.
- Confirmación automática o manual.
- Cancelaciones.
- Anticipación mínima y máxima.
- Intervalos de reserva.
- Límites de reservas activas.
- Requisitos adicionales.
- Asignación manual o automática.
- Gestión de imágenes mediante URL.
- Cambio de portada.
- Requisitos de publicación.
- Publicación y despublicación.
- Desactivación y reactivación de establecimientos.
- Listado independiente de establecimientos inactivos.

### Etapa 4.9: Unificación visual

Implementada:

- Adaptación del estilo de Turtly Usuario a Turtly Admin.
- Nueva paleta turquesa.
- Logos.
- Componentes visuales compartidos.
- Actualización de login, registro y navegación.

### Etapa 5: Gestión de reservas

Etapa actual.

Roadmap:

5.1 Servicio de reservas administrativas.
5.2 Vista de reservas integrada en la navegación, con resumen y acceso al detalle.
5.3 Filtros y paginación mediante la API. Buscador limitado a la página visible.
5.4 Detalle de reserva integrado con el endpoint administrativo.
5.5 Confirmación y rechazo de reservas pendientes desde el detalle.
5.6 Cancelación administrativa de reservas pendientes y confirmadas desde el detalle, con motivo opcional.
5.7 Finalización y registro de inasistencia desde el detalle de reservas confirmadas una vez terminado su horario.
5.8 Verificación manual de códigos de acceso y registro de ingreso desde Reservas.
5.9 Resumen y próximas reservas integrados en el dashboard de Inicio.
5.10 Flujos de reservas y permisos verificados con Turtly Admin, FastAPI y PostgreSQL de pruebas.

Para repetir la prueba integrada desde `turtly_backend`, usa PowerShell con ambos entornos instalados.

```powershell
$env:TURTLY_ADMIN_INTEGRACION = "1"
& ./.venv/Scripts/python.exe -m pytest tests/test_admin_app_integracion.py
```

Las pruebas levantan el backend en loopback, usan transacciones en `turtly_db_test` y conservan el llavero del sistema.
Si el Python de Admin está en otra ubicación, indícala en `TURTLY_ADMIN_PYTHON`.

### Etapa 6: Gestión de personal

Implementado el listado de miembros, con rol y estado de la membresía.
Implementada la incorporación por correo de trabajadores y administradores según los permisos del operador.
Implementado el cambio entre trabajador y administrador para membresías activas por el propietario.
Implementadas la desactivación y reactivación de membresías según el rol del operador y el estado de la cuenta.

Verificados los flujos y permisos de Personal mediante la prueba integrada `test_gestion_de_personal_desde_admin`.
La prueba cubre el aislamiento entre establecimientos y los cambios de permisos durante una sesión activa.

El roadmap anterior describe funcionalidades implementadas durante el desarrollo, pero no garantiza que todas las pruebas de integración y permisos estén ejecutadas. Verifica el estado real antes de considerar una funcionalidad completamente validada.

## 12. Punto exacto donde debemos continuar

Acabamos de implementar el servicio de consulta de reservas administrativas.

El archivo services/reserva_service.py contiene o debería contener:

```python
def obtener_reservas(sesion, id_establecimiento, filtros=None):
    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin",
        params=filtros or {}
    )


def obtener_reserva(sesion, id_establecimiento, id_reserva):
    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}"
    )


def obtener_resumen_reservas(sesion, id_establecimiento):
    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin/resumen"
    )
```

La primera prueba de consulta fue exitosa:

```text
Sesion: []
HTTP: 200
[]
```

Actualmente el establecimiento de prueba no devuelve reservas en la consulta administrativa.

Por lo tanto, todavía no contamos con un ejemplo real de ReservaAdminRespuesta. Debes consultar su esquema directamente en el backend.

El punto 5.1 está implementado parcialmente: la consulta del listado está comprobada, pero faltan validar las consultas de detalle, resumen y operaciones administrativas.

Debemos continuar con los puntos 5.2 y 5.3.

## 13. Contrato confirmado de la API de reservas

Rutas verificadas mediante OpenAPI:

GET /establecimientos/{id_establecimiento}/reservas/admin

GET /establecimientos/{id_establecimiento}/reservas/admin/resumen

GET /establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}

PATCH /establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}/cancelar

PATCH /establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}/estado

POST /establecimientos/{id_establecimiento}/reservas/admin/verificar-codigo

El endpoint de listado devuelve HTTP 200 con una lista de ReservaAdminRespuesta.

Parámetros de consulta confirmados:

- estado: opcional.
- fecha_desde: fecha ISO YYYY-MM-DD, opcional.
- fecha_hasta: fecha ISO YYYY-MM-DD, opcional.
- id_recurso: entero positivo, opcional.
- id_servicio: entero positivo, opcional.
- solo_proximas: booleano, por defecto false.
- limite: entero entre 1 y 100, por defecto 20.
- desplazamiento: entero mayor o igual a 0, por defecto 0.

Estados válidos:

- Pendiente
- Confirmada
- Cancelada
- Finalizada
- Rechazada
- No asistió
- Expirada

El endpoint actualmente no ofrece un parámetro de búsqueda textual ni devuelve un total de resultados.

No inventes parámetros como search, page, total o q.

La paginación debe utilizar limite y desplazamiento.

Si queremos conocer si existe una página siguiente, podemos solicitar un registro adicional o realizar una consulta posterior. Debes respetar el límite máximo de la API.

La búsqueda textual deberá diseñarse teniendo en cuenta que filtrar localmente una página no equivale a buscar en todo el historial. Si consideras necesario implementar búsqueda global en el backend, propón primero el cambio.

## 14. Diseño esperado de la pantalla de reservas

La pantalla principal deberá incluir:

- Encabezado con nombre del establecimiento.
- Título Reservas.
- Botón de actualización.
- Indicadores de resumen si el espacio y la respuesta del backend lo permiten.
- Filtro de estado.
- Filtro por rango de fechas.
- Filtro por recurso y servicio.
- Opción de mostrar próximas reservas.
- Listado de reservas mediante tarjetas.
- Acceso al detalle.
- Paginación.
- Mensaje cuando no existen reservas.
- Manejo de errores y reintento.
- Navegación inferior administrativa.

Cada tarjeta debería mostrar, cuando el esquema real lo permita:

- Identificador de reserva.
- Estado.
- Nombre del cliente.
- Servicio.
- Recurso.
- Fecha.
- Horas de inicio y término.
- Cantidad de personas.

Utiliza colores diferenciados según el estado.

El botón «Verificar código» abre el formulario de registro de ingreso del punto 5.8.

No implementes una funcionalidad de escaneo QR si el backend actual solamente admite un código alfanumérico.

## 15. Reglas para gestionar reservas

No permitiremos cambiar libremente el estado de una reserva mediante un selector genérico.

Las acciones disponibles dependerán del estado, fecha, hora, permisos y reglas del backend.

Debes revisar los esquemas y servicios reales antes de implementar:

- Confirmación.
- Rechazo.
- Cancelación.
- Finalización.
- Inasistencia.
- Verificación de código.
- Expiración.

La reserva debe conservar el historial y no eliminarse físicamente desde la interfaz administrativa.

El backend es responsable de validar conflictos, disponibilidad y transiciones de estado.

## 16. Datos de desarrollo

Hemos utilizado principalmente un establecimiento de prueba:

- ID del establecimiento: 3.
- Nombre histórico: catCafe.
- Zona horaria: America/Santiago.
- Recurso de ejemplo: Mesa interior, ID 63.
- Otro recurso: Mesa terraza, ID 26.
- Servicio de ejemplo: Reserva de mesa interior, ID 18.

Estos valores son únicamente datos de prueba. Pueden haber cambiado durante el desarrollo.

No deben quedar hardcodeados en la aplicación.

Para las pruebas de reservas, utiliza datos controlados y evita alterar innecesariamente los registros existentes.

## 17. Metodología de trabajo

Quiero avanzar de manera ordenada, por etapas y subetapas.

Ahora que trabajaré contigo en Codex, puedes modificar directamente los archivos del proyecto.

Sin embargo:

- Analiza primero la arquitectura existente.
- Reutiliza los componentes compartidos.
- No generes una nueva aplicación desde cero.
- No reemplaces archivos innecesariamente.
- No cambies funcionalidades existentes sin justificarlo.
- No modifiques Turtly Usuario sin autorización, porque mis compañeros trabajan en esa aplicación.
- Prioriza los cambios en Turtly Admin.
- Si necesitas modificar el backend, explica el motivo y las consecuencias primero.
- Mantén compatibilidad con Android.
- No agregues dependencias innecesarias.
- No expongas contraseñas ni credenciales.
- No elimines pruebas existentes.
- Realiza pruebas después de cada implementación.
- No afirmes que una prueba pasó si no se ejecutó.
- Indica qué archivos modificaste.
- Explica brevemente las decisiones técnicas.
- Mantén actualizado el roadmap.
- No realices operaciones Git destructivas.
- No implementes todas las etapas restantes de una sola vez.

## 18. Primera tarea

Comienza inspeccionando los proyectos adjuntos.

Necesito que:

1. Revises Turtly Admin y su estructura actual.
2. Revises los componentes y estilos compartidos.
3. Compruebes services/reserva_service.py.
4. Inspecciones los routers, esquemas y servicios administrativos de reservas del backend.
5. Compruebes si ya existe una pantalla provisional de reservas.
6. Identifiques la estructura exacta de ReservaAdminRespuesta.
7. Compruebes la estructura del resumen administrativo.
8. Implementes o completes los puntos 5.2 y 5.3: pantalla de reservas, filtros y paginación.
9. Integres la pantalla con main.py y la navegación existente.
10. Compruebes la sintaxis y ejecutes las pruebas que sean posibles.
11. Indiques las pruebas manuales que debo realizar.

Mantén el diseño visual actual de Turtly.

Si encuentras inconsistencias entre este contexto y el código real, prioriza el código real y explícame las diferencias.

No avances todavía a la gestión de personal ni implementes todas las acciones de reservas. Primero debemos estabilizar el listado de reservas y sus filtros.

## Actualización del proyecto — Etapa 9

### Estado actual

- Etapas 1 a 6: desarrollo funcional de Turtly Admin completado.
- Etapa 4.9: unificación visual con Turtly Usuario completada.
- Etapa 7: auditoría y estabilización pendiente hasta finalizar Turtly Usuario.
- Etapa 8: integración completa pendiente hasta finalizar Turtly Usuario.
- Etapa 9: mejoras funcionales, actualmente en desarrollo.
- Etapa 10: despliegue remoto realizado.
- Etapa 11: compilación Android pendiente.
- Etapa 12: documentación y entrega pendiente.

No avanzar a las etapas 7, 8, 11 y 12 hasta recibir autorización.

### Alcance definitivo de las mejoras funcionales

Solamente se incorporarán tres funcionalidades adicionales:

- Calendario administrativo.
- Reservas manuales desde Admin.
- Sistema de notificaciones.

No incorporar funcionalidades adicionales fuera de este alcance sin autorización.

### Calendario administrativo

- Utilizar `admin_pc.py`, ubicado en el proyecto Turtly Usuario, como referencia visual y funcional.
- Adaptar el diseño de escritorio a dispositivos móviles.
- Evaluar orientación vertical y horizontal.
- Priorizar la visualización de recursos, horarios, reservas y bloqueos.
- Permitir acceder al detalle de una reserva desde el calendario.
- Integrar posteriormente la creación de reservas manuales desde franjas horarias.
- Mantener compatibilidad con Windows y Android.
- No modificar `admin_pc.py` original.

### Reservas manuales

- Permitir crear reservas desde la pantalla de reservas y desde el calendario.
- Contemplar clientes registrados y clientes externos sin cuenta.
- No utilizar cuentas ficticias para representar clientes externos.
- Reutilizar las validaciones de disponibilidad del backend.
- Registrar el origen de la reserva y el miembro responsable de su creación.
- Mantener compatibilidad con las reservas existentes.
- Justificar cualquier modificación del modelo de datos antes de implementarla.

### Notificaciones

- Priorizar notificaciones persistentes almacenadas en el backend.
- Generar notificaciones desde los eventos del backend.
- Incorporar una campana con contador de notificaciones sin leer.
- Implementar un centro de notificaciones.
- Permitir actualización automática mientras la aplicación esté abierta.
- Respetar los permisos, roles y membresías.
- Preparar la futura integración con Turtly Usuario.
- Evaluar Firebase Cloud Messaging para las notificaciones push durante la etapa de compilación Android.

### Infraestructura remota

El backend ya está desplegado en un servidor remoto:

http://18.189.23.231/

Reglas:

- Realizar primero las modificaciones y pruebas en el entorno local.
- Mantener la configuración de la URL de la API centralizada.
- No hardcodear direcciones IP en las pantallas.
- No ejecutar migraciones en la base de datos remota sin autorización.
- No desplegar cambios sin autorización.
- No utilizar la base de datos remota para pruebas destructivas.
- Mantener las credenciales fuera del repositorio.
- Considerar HTTPS como requisito antes de utilizar el sistema en producción.

### Orden de implementación

- 9.1: análisis y planificación.
- 9.2: calendario administrativo.
- 9.3: reservas manuales.
- 9.4: notificaciones.
- 9.5: pruebas y cierre de la etapa.

Avanzar por subetapas y esperar autorización antes de comenzar la siguiente.

### Restricciones sobre Turtly Usuario

Mis compañeros continúan desarrollando Turtly Usuario.

Este proyecto puede consultarse como referencia técnica, visual y funcional, pero no debe modificarse sin autorización.

Cualquier cambio del backend debe mantener, en la medida de lo posible, la compatibilidad con la aplicación de usuarios.

Si un cambio implica romper el contrato actual de la API, informar antes de implementarlo.

### Seguimiento del desarrollo

Después de cada subetapa:

- Informar los archivos creados y modificados.
- Explicar las decisiones técnicas importantes.
- Registrar las pruebas ejecutadas y sus resultados reales.
- Indicar problemas y pruebas pendientes.
- Actualizar ROADMAP.md.
- Actualizar ARCHITECTURE.md si cambia la arquitectura.
- Actualizar CHANGELOG.md si se incorporan funcionalidades.
- No realizar commits, pushes, merges ni despliegues sin autorización.

El código actual de los proyectos tiene prioridad sobre descripciones antiguas de este documento. Si existen inconsistencias, identificarlas y comunicarlas antes de realizar cambios importantes.

