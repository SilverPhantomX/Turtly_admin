# Historial de cambios de Turtly Admin

## En desarrollo · etapa 9

### 9.2.3 Vista diaria del calendario

- Se añadió el acceso «Calendario» desde Reservas. La pantalla abre la fecha local del establecimiento y muestra reservas y bloqueos en orden cronológico con los componentes y colores existentes.
- Se incorporaron los estados de carga, error con reintento y jornada vacía. La agenda se recarga desde el encabezado.
- Pasaron 23 pruebas con FastAPI local y PostgreSQL de pruebas. La prueba integrada `test_calendario_diario_desde_admin` comprobó el acceso, un solapamiento de medianoche, una falla de conexión controlada, el reintento y la jornada vacía. El dibujo proporcional de reservas, bloqueos y horarios queda para 9.2.4.

### 9.2.2 Consultas del calendario

- Las consultas administrativas pueden recuperar reservas y bloqueos por solapamiento con la jornada del establecimiento. Los listados conservan su comportamiento al omitir los filtros nuevos.
- El servicio de calendario de Admin reúne todas las páginas de reservas y los bloqueos activos del día, incluidos los pasados de esa jornada.
- Pasaron 37 pruebas de la API con PostgreSQL de pruebas. Cubren el listado anterior, solapamientos en un día de 23 horas, límites de medianoche, paginación y permisos. También se verificaron los parámetros, la paginación y la propagación de errores del servicio de Admin con respuestas simuladas. Queda pendiente integrar y comprobar la vista.

### 9.2.1 Diseño del calendario diario

- Se definieron el acceso desde Reservas, la línea de tiempo para un recurso en formato compacto, la grilla de recursos en formato ancho y el retorno desde el detalle. [Diseño y esquema de pantalla](ARCHITECTURE.md#921--diseño-del-calendario-diario).
- Se comprobó que el diseño parte del encabezado, los estilos de estado y la navegación de Admin. La verificación fue documental. La interacción, el renderizado y la orientación se probarán con la vista implementada.

### 9.1 Análisis y planificación

- Se incorporó el [roadmap](ROADMAP.md) con las etapas 1–6 completadas, las etapas 7 y 8 pendientes de Turtly Usuario y el despliegue inicial registrado en la etapa 10.
- Se documentaron el comportamiento de `admin_pc.py`, la propuesta de calendario diario adaptable, los límites de la API actual y las alternativas para reservas manuales y notificaciones. [Arquitectura y análisis](ARCHITECTURE.md).
- Se revisaron los archivos de los tres proyectos y la URL configurada del servidor. El intento de conexión HTTP desde el entorno de trabajo no obtuvo respuesta. La disponibilidad y la versión remotas quedaron sin verificar.
- La subetapa fue documental. Las pruebas de aplicación, backend y dispositivo se realizarán con las implementaciones de 9.2–9.4.

## Base funcional · etapas 1–6

- Etapas 1–4. Acceso, establecimientos, recursos, servicios, asociaciones, horarios, bloqueos, configuración, publicación y unificación visual.
- Etapa 5. Listado y detalle administrativos, acciones por estado, verificación de códigos de acceso, resumen y próximas reservas.
- Etapa 6. Listado e incorporación de personal, cambio de rol y desactivación y reactivación de membresías.
- La verificación integrada de la etapa 6 registró 107 pruebas aprobadas en la batería de reservas, personal, permisos y auditoría. Incluyó Turtly Admin, FastAPI y PostgreSQL de pruebas. Es un resultado histórico, previo a la etapa 9.
