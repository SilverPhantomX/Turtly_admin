# Roadmap de Turtly Admin

Este documento recoge el estado y el orden de trabajo acordados en la actualización de la etapa 9 de [AGENTS.md](AGENTS.md#actualización-del-proyecto--etapa-9). Las indicaciones de ese archivo que todavía sitúan el proyecto en 5.1–5.3 corresponden al contexto histórico. Consulta [ARCHITECTURE.md](ARCHITECTURE.md) para el análisis técnico y [CHANGELOG.md](CHANGELOG.md) para el registro de cambios y pruebas.

## Estado de las etapas

| Etapa | Estado | Alcance |
| --- | --- | --- |
| 1 | Completada | Acceso, sesión, establecimientos, navegación y perfil. |
| 2 | Completada | Recursos, servicios y asociaciones. |
| 3 | Completada | Horarios, bloqueos y consulta de disponibilidad. |
| 4 | Completada | Configuración, imágenes por URL, publicación y unificación visual. |
| 5 | Completada | Gestión de reservas, códigos de acceso, resumen y próximas reservas. |
| 6 | Completada | Personal, roles, desactivación y reactivación de membresías. |
| 7 | Pendiente de Turtly Usuario | Auditoría general y estabilización. |
| 8 | Pendiente de Turtly Usuario | Integración completa. |
| 9 | En curso | Calendario administrativo, reservas manuales y notificaciones. |
| 10 | Despliegue inicial realizado | Las actualizaciones de la etapa 9 requieren autorización. |
| 11 | Pendiente | Compilación Android y eventual integración de push. |
| 12 | Pendiente | Documentación final y entrega. |

## Etapa 9

El alcance se limita a calendario, reservas manuales y notificaciones. Quedan fuera pagos, estadísticas avanzadas, exportaciones, listas de espera y subida de fotografías.

### 9.1 Análisis y planificación · completado

Revisión estática de los tres proyectos, de la referencia de escritorio y de la configuración de conexión. El análisis y las decisiones técnicas están en [ARCHITECTURE.md](ARCHITECTURE.md).

### 9.2 Calendario administrativo · en curso

| Punto | Entrega |
| --- | --- |
| 9.2.1 · completado | Diseño diario compacto y ancho, con acceso desde Reservas, navegación, cabeceras y gestos documentados en [ARCHITECTURE.md](ARCHITECTURE.md). |
| 9.2.2 · completado | Consultar por solapamiento en la zona del establecimiento, con paginación de reservas y soporte para bloqueos pasados de la jornada. Se conservó el contrato de los listados existentes. |
| 9.2.3 · completado | Vista diaria desde Reservas con agenda cronológica de la jornada local y estados de carga, error con reintento y vacío. |
| 9.2.4 · siguiente | Dibujar reservas, horarios y bloqueos con la zona e intervalo del establecimiento. |
| 9.2.5 | Añadir navegación por fecha, Hoy, filtros y actualización. |
| 9.2.6 | Integrar el detalle con retorno al calendario, conservando fecha y filtros. |
| 9.2.7 | Validar distribución vertical y horizontal, desplazamiento y ciclo de orientación. |
| 9.2.8 | Ejecutar pruebas de permisos, fechas, solapamientos, navegación y rendimiento. Registrar la validación pendiente de dispositivo si aún no existe un APK. |

La vista semanal o mensual de ocupación se evaluará según su utilidad móvil una vez validada la diaria. El selector de fecha puede usar un calendario mensual desde la primera versión.

### 9.3 Reservas manuales · pendiente

| Punto | Entrega |
| --- | --- |
| 9.3.1–9.3.2 | Cerrar el contrato, los permisos y las reglas administrativas. Decidir cómo identificar a clientes registrados y externos, y cómo registrar origen y operador. |
| 9.3.3–9.3.4 | Implementar migración, API y pruebas de reglas, concurrencia y compatibilidad con reservas existentes. |
| 9.3.5–9.3.7 | Integrar servicios y formulario en Admin, con consulta de disponibilidad y validación final al guardar. |
| 9.3.8–9.3.9 | Abrir el formulario desde Reservas y desde el calendario con recurso y hora precargados cuando corresponda. Actualizar calendario, listado y dashboard. |
| 9.3.10 | Ejecutar pruebas integradas con clientes registrados y externos. Verificar el contrato que consume Turtly Usuario. |

### 9.4 Notificaciones · pendiente

| Punto | Entrega |
| --- | --- |
| 9.4.1–9.4.2 | Definir eventos y destinatarios. Crear el modelo persistente y la migración. |
| 9.4.3–9.4.6 | Generar avisos desde los servicios del backend, exponer consultas y operaciones de lectura, integrar eventos y recordatorios y probar permisos, concurrencia y reversión de transacciones. |
| 9.4.7–9.4.10 | Integrar servicios de Admin, centro de notificaciones, campana y contador. Actualizar automáticamente mientras la aplicación esté abierta. |
| 9.4.11–9.4.12 | Documentar los requisitos de push para la etapa 11 y probar los flujos persistentes y la actualización en primer plano. |

### 9.5 Cierre · pendiente

Comprobar las tres mejoras y sus regresiones directas, revisar las migraciones y registrar los resultados. Preparar la actualización remota y un commit descriptivo. El despliegue, las migraciones remotas y las operaciones Git requieren autorización. La auditoría general y la integración completa permanecen en las etapas 7 y 8.

## Continuidad entre sesiones

Al cerrar cada subetapa, actualizar el estado y siguiente punto aquí, registrar contratos y decisiones técnicas en [ARCHITECTURE.md](ARCHITECTURE.md) cuando cambien y anotar en [CHANGELOG.md](CHANGELOG.md) los cambios, las pruebas ejecutadas y las pendientes. Esperar autorización antes de comenzar la siguiente subetapa. Si hace falta cambiar el backend, explicar primero el alcance y el impacto. Probar en desarrollo antes de preparar cambios remotos. Turtly Usuario se consulta como referencia y cualquier modificación requiere autorización.
