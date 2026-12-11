# Arquitectura de Turtly Admin

## Base actual

Turtly Admin y Turtly Usuario son aplicaciones Python con Kivy y KivyMD. Turtly Backend expone una API FastAPI sobre PostgreSQL con SQLAlchemy y Alembic. Admin conserva la sesión y la membresía del establecimiento seleccionado en `main.py`. Las pantallas consumen la API mediante los módulos de `services/`, con `Sesion` para peticiones autenticadas y renovación de tokens. `services/tareas.py` ejecuta consultas en hilos y devuelve resultados al hilo de UI mediante `Clock`. Las cargas deben comprobar que la pantalla y el establecimiento siguen vigentes antes de mostrar una respuesta.

Se reutilizarán `views/estilos.py`, `views/componentes.py`, `views/header.py`, `views/barra_navegacion.py` y la paleta de estados de `views/formato_reservas.py`. La navegación inferior conserva Inicio, Reservas, Gestión y Perfil. Las vistas anchas que lo necesiten pueden usar el espacio disponible de la ventana.

`Turtly_Admin/config/api_config.py` y `reservas/config/api_config.py` apuntan al backend remoto informado, `http://18.189.23.231`. La configuración local anterior documentada en `AGENTS.md` sirve como referencia de desarrollo. La comprobación HTTP desde el entorno de trabajo falló antes de recibir respuesta. Se desconoce la versión desplegada y la configuración del proxy, TLS y workers remotos. Mantener la dirección centralizada. El uso en producción requiere HTTPS y verificar la política de red del APK. Las pruebas de los cambios se harán con un backend y datos de desarrollo.

## 9.1 · Análisis del calendario administrativo

### Qué hace el panel de escritorio

- `reservas/admin_pc.py` fija la ventana en 1150 × 680, registra el dashboard y conecta `RepositorioAdminJSON("datos/reservas.json")`.
- `reservas/views/admin/admin_view.py` monta una barra lateral y un gestor de pantallas con Calendario como vista inicial, Reservas y un Perfil provisional.
- `reservas/views/admin/barra_admin.py` muestra un selector mensual a la izquierda y una grilla semanal a la derecha. Pulsar un día selecciona su semana. Las columnas son lunes a viernes y las filas usan `HORAS`. Las salas aparecen como texto dentro de cada celda. Una celda con reservas abre un diálogo con sus datos. La pantalla lee al entrar y vuelve a consultar el JSON cada diez segundos, con redibujado al detectar cambios.
- `reservas/services/agenda.py` separa la agrupación de la UI. Agrupa por fecha y hora exacta de inicio, con horarios fijos y cinco días hábiles. El formato de esa fuente carece de los intervalos completos y del contexto de establecimiento necesarios para representar la ocupación real.

Se conserva el selector de fecha, el eje horario, la distinción visual de ocupación y el acceso al detalle al pulsar. Se reaprovecha la separación entre procesamiento de intervalos y dibujo. Los datos provendrán de la API y la jornada se construirá con todos los días de funcionamiento y los recursos del establecimiento.

### Diseño diario y orientación

Entrada propuesta desde Reservas. Barra compacta con fecha, día anterior y siguiente, Hoy, filtros y actualizar. En vertical, mostrar un recurso seleccionado con su línea de tiempo y permitir cambiar de recurso. En horizontal o ventana ancha, mantener la hora a la izquierda y una columna por recurso, con cabeceras alineadas y un área de desplazamiento coordinada en ambos ejes. Evitar contenedores táctiles anidados que compitan por el mismo gesto. Limitar widgets al contenido visible si el volumen lo requiere.

Dibujar tramos continuos según su duración y recortarlos al día visible. Usar rótulos además del color para distinguir reservas, bloqueos generales o por recurso, y horario fuera de funcionamiento. Las pendientes vigentes y las confirmadas pueden ocupar el tramo. Finalizadas, canceladas, rechazadas, inasistencias y expiradas se muestran como historial. Una pendiente vencida puede seguir figurando como pendiente hasta el siguiente proceso de expiración; su presentación debe reflejar la vigencia sin cambiar el estado por cuenta propia. El filtro de servicio puede resaltar sus reservas y mantener visibles los conflictos de otros servicios en el mismo recurso. Una franja visualmente libre sólo indica ausencia de ocupación mostrada. Al tocar una reserva, abrir su detalle por identificador y conservar fecha, recurso y filtros al volver. En 9.3, la franja podrá pasar fecha y recurso a creación para verificar disponibilidad en la API.

Diseño principal adaptable al ancho, con el mismo estado al redimensionar en Windows. En 9.2.7 se evaluará un control opcional para permitir o solicitar horizontal en la actividad Android sólo al entrar al calendario y restaurar la política anterior al salir, incluso al abrir un detalle. Mantener una distribución usable si Android ignora la solicitud o recrea la actividad. En pantallas grandes Android 16 puede ignorar estas solicitudes para apps que apunten a API 36 o superior. Admin aún no tiene su propio `buildozer.spec` en el repositorio; el de Usuario es vertical y pertenece a su aplicación. La comprobación en dispositivo requiere el APK de Admin. [Referencia de Android](https://developer.android.com/reference/android/app/Activity.html).

### Contratos reutilizables y cambios de API

En esta tabla, las rutas se leen bajo `/establecimientos/{id_establecimiento}`.

| API existente | Uso en el calendario y límites |
| --- | --- |
| `GET /reservas/admin` y `GET /reservas/admin/{id_reserva}` | Fuente de reservas y detalle. Filtros de fecha local, recurso y servicio. El listado usa `limite` de hasta 100 y `desplazamiento`. Filtra por fecha de inicio de forma predeterminada y por solapamiento con `incluir_solapadas=true` y ambas fechas. |
| `GET /recursos`, `GET /servicios` y `GET /asociaciones` | Columnas, filtros y asociaciones. Conservar la referencia de recursos desactivados al consultar reservas históricas. |
| `GET /horarios` | Horario semanal por recurso, con días 1 a 7 y tramos de apertura y cierre. La API de horarios exige cierre posterior a apertura en el mismo día; cualquier política de aperturas nocturnas queda fuera de 9.2. El renderizador sí debe manejar reservas y bloqueos que crucen medianoche. |
| `GET /bloqueos` | Bloqueos por recurso o generales. Con ambas fechas aplica el filtro por solapamiento. Las banderas de pasados e inactivos conservan su efecto con o sin rango. |
| `GET /configuracion` y `GET /admin` del establecimiento | Intervalo de reserva y zona horaria IANA. Usar la zona del establecimiento aun en jornadas sin reservas. |
| `GET /disponibilidad` | Consulta pública por día, servicio, capacidad y recurso cuando corresponde. Exige un establecimiento público y limita fechas y asignación según las reglas del cliente. En modo automático omite los recursos de la respuesta. No cubre una vista administrativa general ni sustituye la validación al guardar. |

Las lecturas administrativas anteriores permiten propietario, administrador y trabajador con membresía vigente. Los filtros de calendario implementados en 9.2.2 reutilizan esa autorización.

Calcular el inicio y el fin a partir de medianoches locales consecutivas. Consultar el solapamiento con límites semiabiertos, `inicio < fin_de_jornada` y `término > inicio_de_jornada`. Representar posiciones a partir de instantes comparables y convertir a horas locales para las etiquetas. Esto permite distinguir instantes repetidos en cambios de hora y contemplar jornadas de 23 o 25 horas. Las pruebas deben cubrir límites exactos, husos distintos al del dispositivo, bloqueos pasados, varias páginas, respuestas tardías, permisos revocados y establecimientos con muchos recursos.

## 9.2.1 · Diseño del calendario diario

### Acceso y controles

Añadir un botón de texto e icono «Calendario» en el área de acciones de Reservas, junto a «Verificar código». En el ancho compacto se apilan. El calendario es una pantalla secundaria de Reservas con el encabezado del establecimiento, botón Volver y Actualizar. La navegación inferior conserva las cuatro secciones actuales. Al regresar al listado se conservan filtros y página.

El selector de fecha ocupa una fila con anterior, fecha y siguiente. Pulsar la fecha abre un selector de día. «Hoy» usa la fecha local del establecimiento. Los controles de recurso y servicio van en una segunda fila o en el panel de filtros cuando el ancho es reducido. Los nombres largos pueden truncarse visualmente en las cabeceras, con el nombre completo en el selector. En la primera visita se abre Hoy. Si se vuelve desde el detalle, se conservan jornada, filtros y posición de desplazamiento. Al cambiar de establecimiento se descarta la selección anterior.

### Esquema de pantalla

```text
Compacto                         Ancho
‹ Establecimiento     Actualizar  ‹ Establecimiento                  Actualizar
Calendario                        Calendario
‹   Fecha   ›      Hoy  Filtros   ‹   Fecha   ›        Hoy   Recurso   Servicio
Hora   Recurso seleccionado      Hora │ Recurso A    │ Recurso B    │ Recurso C
       [Reserva confirmada]            │ [Confirmada] │ [Bloqueo]    │
       [Bloqueo]                       │              │              │ [Pendiente]
       [Fuera de horario]              │ Fuera de horario           │
```

En compacto se muestra un recurso y se recorre la jornada verticalmente. En ancho, cada recurso tiene su columna. Activar el formato ancho cuando quepan el eje horario y al menos dos columnas de ancho legible. El cambio depende del ancho disponible y conserva el mismo estado, incluso en escritorio al redimensionar. Definir los tamaños definitivos con la primera vista renderizada. Usar una sola superficie de gestos para la grilla. El movimiento vertical desplaza horas y bloques juntos. El horizontal mueve únicamente columnas y sus cabeceras. La barra de fecha y la cabecera de recursos permanecen visibles. Los gestos sobre la grilla desplazan el contenido; el cambio de día se hace con los controles de fecha.

### Lectura de la ocupación

- Usar la paleta compartida de reservas y una etiqueta de estado. Cada bloque de reserva abre el detalle existente, con el identificador de la reserva y retorno al calendario.
- Un bloqueo general ocupa las columnas afectadas y se identifica como «Bloqueo general». Los bloqueos de un recurso se marcan en su columna. El fondo atenuado y el rótulo «Fuera de horario» indican los tramos fuera de funcionamiento.
- Las reservas históricas superpuestas se muestran en un carril secundario para que pueda seleccionarse cada una y distinguirse la ocupación activa. Al aplicar el filtro por servicio se mantiene visible cualquier ocupación activa de otro servicio en el recurso mostrado.
- Cuando hay horario y ninguna reserva, la jornada conserva el eje y los bloqueos. Si no hay recursos, se muestra un estado vacío. Ante una carga fallida, se ofrece Reintentar y se evita presentar los datos de otra fecha o establecimiento como si correspondieran a la selección actual.

La validación visual comprobará la ventana de desarrollo de 400 × 600, nombres largos y ventanas anchas con más columnas de las que caben. También verificará que se puede volver del detalle al mismo tramo y que el desplazamiento de la grilla no activa reservas accidentalmente. Este diseño cubre 9.2.1. Las consultas corresponden a 9.2.2 y la implementación visual comienza en 9.2.3.

## 9.2.2 · Consultas de una jornada

`obtener_ocupacion_diaria(sesion, id_establecimiento, fecha)`, en `services/calendario_service.py`, recibe un `date` y devuelve las listas completas de reservas y bloqueos. Envía esa fecha local como ambos límites. La API convierte el fin a la medianoche del día siguiente en la zona del establecimiento y aplica el solapamiento con comparaciones estrictas. Una reserva o un bloqueo que termina justo al comenzar la jornada, o que empieza justo al terminarla, queda fuera. El rango es obligatorio en el modo de solapamiento de reservas y las fechas de bloqueos se proporcionan juntas. Un rango incompleto o inválido devuelve 422.

El servicio recorre páginas de hasta 100 reservas, conserva todos sus estados e incluye bloqueos generales y específicos. Solicita `incluir_pasados=true` para consultar jornadas históricas y mantiene excluidos los bloqueos desactivados. Entrega ambas listas cuando las dos lecturas terminan correctamente y propaga errores para que la pantalla pueda reintentar. El dibujo y recorte de intervalos se incorporarán con la vista.

## 9.2.3 · Pantalla diaria

`views/calendario.py` registra una agenda cronológica bajo la sección Reservas. Al entrar, `obtener_jornada_actual` obtiene la zona del establecimiento por la API administrativa, determina su fecha local y llama a `obtener_ocupacion_diaria`. Si un bloqueo hace referencia a un recurso ausente en las reservas del día, consulta el catálogo de recursos, incluidos los inactivos, para poder mostrar su nombre.

Las tarjetas usan los componentes de Admin y los colores de estado de Reservas. La agenda muestra las horas locales y explicita las fechas si el intervalo cruza medianoche. Una respuesta vacía indica que la consulta no encontró reservas ni bloqueos para ese día. Una consulta fallida presenta el error correspondiente y ofrece reintentar si el fallo es recuperable. La pantalla consulta en segundo plano y descarta respuestas de otra sesión, establecimiento o visita a la pantalla. Las tarjetas de esta subetapa muestran los intervalos completos. En 9.2.4 se representarán los horarios y la duración sobre el eje de la jornada. La navegación por fechas y la apertura del detalle corresponden a 9.2.5 y 9.2.6.

## 9.1 · Análisis de reservas manuales

El `POST /establecimientos/{id_establecimiento}/reservas` actual toma la identidad del cliente autenticado. `Reserva.id_usuario` es obligatorio en la base y los esquemas administrativos también esperan un objeto `usuario`. El backend toma precio y moneda del servicio y determina el estado por `confirmacion_automatica`. Ya existen la lógica de disponibilidad, la exclusión de solapamientos en PostgreSQL para pendientes y confirmadas, el bloqueo transaccional por establecimiento, la expiración y la auditoría. El modelo inspeccionado carece de origen y de un campo para el operador que crea la reserva. `id_usuario_ingreso` identifica al operador de check-in.

Propuesta para 9.3. Crear una operación administrativa autenticada con permisos explícitos y reutilizar una operación de creación común bajo la misma transacción. Mantener el servicio y recurso activos y asociados, el modo de asignación, la duración y el intervalo, los horarios y bloqueos, la capacidad, el conflicto y el precio del servicio. Capturar fecha y hora del establecimiento con desplazamiento, cantidad, motivo cuando sea requerido y observaciones opcionales. Registrar origen y operador mediante la identidad de la sesión y auditoría. Mantener como propuesta inicial la política de confirmación vigente. Antes de implementar, definir el permiso de trabajadores y resolver si anticipación mínima y máxima, cupo por cliente, asignación automática y requisito de publicación se aplican igual a cada canal. Para una reserva en curso de atención presencial, cualquier excepción se decide en el backend y queda probada y auditada.

| Alternativa de cliente | Impacto |
| --- | --- |
| Usuario registrado | Vincular su `id_usuario` mediante una búsqueda acotada, por ejemplo correo exacto con autorización. Usar el listado por identidad de Turtly Usuario para que aparezca sin cambios de UI, comprobando el contrato y el acceso por titular. |
| Datos de contacto en la reserva · propuesta inicial | Permitir `id_usuario` nulo para externos y exigir un nombre para ese caso. Guardar teléfono o correo sólo cuando corresponda. Simplifica la primera versión y conserva los datos de contacto de la ocasión. Evitar que el contacto aparezca en listados o avisos que sólo necesitan el nombre. |
| Entidad de clientes externos por establecimiento | Facilita atender clientes frecuentes y reutilizar contacto. Requiere identidad, permisos, retención y gestión de duplicados propios. Se justifica si el flujo necesita fichas reutilizables. |

Descartar cuentas ficticias. La opción inicial requeriría una migración con restricciones por tipo de cliente y un valor de origen compatible para reservas existentes. Revisar esquemas, lecturas, transiciones y auditoría que supongan usuario obligatorio. Preservar el contrato para reservas de clientes registrados y sus consultas por identidad. Admin debe adaptar listado, detalle, calendario y dashboard, que actualmente leen `usuario.nombre`. El cupo por cliente registrado puede seguir contando por identificador; hace falta una política explícita para externos. Probar pertenencia al establecimiento, creación simultánea, reintentos tras timeout, integridad de reservas antiguas y visibilidad correcta en ambos clientes.

## 9.1 · Análisis de notificaciones

El backend inspeccionado carece de un modelo y una API de notificaciones. Ya dispone de auditoría en servicios de reservas y personal, y de un worker de expiración iniciado desde el ciclo de vida de FastAPI cuando está habilitado. Esos servicios permiten ubicar los eventos de dominio y el worker aporta un patrón de ejecución de lotes acotados.

1. **Persistencia.** Guardar notificaciones por destinatario en PostgreSQL, con establecimiento cuando corresponda, referencia opcional a reserva, tipo, título, texto, creación y fecha de lectura. Usar una clave única por destinatario y evento para manejar reintentos, e índices para bandeja y contador. Los cambios de reservas y membresías deben insertar las notificaciones en la misma transacción; una reversión también revierte el aviso. Definir destinatarios por evento, cuenta y membresía vigente. Filtrar también al consultar y marcar leídas para impedir acceso tras una revocación. Los avisos personales de cambio de membresía deben limitar la información que revelan después de perder acceso. Aplicar la misma validación al entrar al detalle desde una notificación. Exponer consulta paginada, contador, lectura individual e idempotente y lectura masiva.
2. **Actualización en primer plano.** Añadir campana y contador al encabezado común de las pantallas aplicables. El centro muestra título, texto, fecha, lectura y acceso al detalle si procede, con estado vacío, actualización manual y reintento. Consultar el contador periódicamente mientras la app esté en primer plano, renovar la bandeja al entrar, pausar al cerrar sesión o ir a segundo plano y evitar solicitudes simultáneas. Limpiar resultados al cambiar de sesión o de ámbito.
3. **Push en etapa 11.** Preparar identificadores y navegación, con la bandeja persistente como origen de verdad. La integración con FCM requerirá proyecto Firebase, registro de la app Android, configuración Gradle y manifiesto, integración nativa con python-for-android, permisos en tiempo de ejecución desde Android 13 y registro y renovación de tokens del dispositivo en el servidor. Las credenciales de envío pertenecen al servidor. Verificar recepción en primer plano y segundo plano, y revalidar acceso al abrir un aviso. [Guía de FCM para Android](https://firebase.google.com/docs/cloud-messaging/android/get-started).

Priorizar alta de reservas pendientes o confirmadas, cancelación por cliente, avisos de inicio y vencimiento próximos, e incorporación y cambios de personal. Preparar eventos de confirmación, rechazo, cancelación, recordatorios y expiración para el futuro cliente. Para los recordatorios, reutilizar el patrón del worker en una tarea acotada por ventanas de tiempo y lotes, con deduplicación en la base y comprobación del estado al ejecutar. Probar reinicio, ejecución simultánea de varios procesos, reservas canceladas o reprogramadas, revocación de membresías y reversión de transacciones. PostgreSQL y el mecanismo de workers existente cubren la propuesta inicial.

## Archivos previstos

| Subetapa | Turtly Admin | Turtly Backend |
| --- | --- | --- |
| 9.2 | Consultas en `services/calendario_service.py` y `services/bloqueo_service.py`. Pantalla en `views/calendario.py`, registrada en `main.py` y accesible desde `views/reservas.py`. Pendientes el dibujo proporcional, controles de fecha, detalle y adaptación de la grilla. | Filtros implementados en `routers/reserva_admin_router.py`, `services/reserva_service.py`, `routers/bloqueo_router.py` y `services/bloqueo_service.py`. Pruebas en `tests/test_calendario_admin.py` y `tests/test_admin_app_integracion.py`. |
| 9.3 | Formulario y servicio de reserva manual. Integrar refresco y cliente externo en calendario, `views/reservas.py`, `views/detalle_reserva.py` y `views/inicio.py`. | `models/reserva_model.py`, `schemas/reserva_schema.py`, router y servicio administrativo, reglas compartidas de `services/reserva_service.py` y `services/disponibilidad_service.py`, migración y pruebas. Revisar auditoría, check-in y expiración por dependencias de `id_usuario`. |
| 9.4 | Nuevo servicio y pantalla de notificaciones, `views/header.py` y ciclo de vida y rutas en `main.py`. Pruebas de bandeja, contador y navegación. | Nuevo modelo, esquema, migración, router y servicio. Integración con `services/reserva_service.py`, `services/personal_service.py`, `services/expiracion_service.py`, workers y `main.py`. Pruebas de persistencia y permisos. |

En cada subetapa se confirmarán los archivos exactos y las pruebas necesarias. Ver [ROADMAP.md](ROADMAP.md) para el orden de implementación.
