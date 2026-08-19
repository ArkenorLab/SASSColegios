# API — Happy Face

REST versionada bajo `/api/v1`. Convenciones: paginación (`page`/`page_size`),
filtros/búsqueda por query params, errores consistentes
(`{code, message, details}` + status HTTP correcto), DTOs de entrada/salida
separados de los modelos ORM (evita mass assignment), rate limiting en
endpoints de auth y de descarga de archivos.

## Implementado hoy

| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| GET | `/health` | Liveness — el proceso está vivo | — |
| GET | `/ready` | Readiness — valida conexión a PostgreSQL y Redis | — |
| POST | `/api/v1/auth/login` | Login (email+password, `remember_me` opcional). Bloquea la cuenta tras 5 intentos fallidos (15 min). | — |
| POST | `/api/v1/auth/logout` | Invalida la sesión actual. | Sesión |
| GET | `/api/v1/auth/me` | Usuario autenticado actual. | Sesión |
| POST | `/api/v1/auth/change-password` | Cambia la contraseña e invalida **todas** las sesiones del usuario. | Sesión |
| POST | `/api/v1/auth/forgot-password` | Solicita recuperación de contraseña (mensaje genérico, no revela si el correo existe). | — |
| POST | `/api/v1/auth/reset-password` | Restablece la contraseña con el token del correo de recuperación (JWT firmado, vence en 1 hora — no se marca como "usado" en BD/Redis, así que un mismo token es válido varias veces dentro de esa hora). | — |
| POST | `/api/v1/auth/activate-account` | El acudiente define su propia contraseña con el enlace de activación (nunca una contraseña temporal). | — |
| POST | `/api/v1/auth/activate-staff-account` | Equivalente a `/activate-account` para cuentas de personal (Director/Docente) invitadas o creadas por `/institutions/signup` — mismo principio, token con salt distinto. | — |
| POST | `/api/v1/institutions/signup` | Alta de una institución nueva (SaaS, Fase 24): crea la `Institution` y activa por el mismo flujo de arriba al primer Director. `400` si el identificador (slug) tiene formato inválido, `409` si el slug o el correo del Director ya existen. | — |
| GET | `/api/v1/institutions/by-slug/{slug}` | Marca pública de una institución (nombre/logo/color/acento) para mostrarla antes de autenticar en `/g/{slug}/login`. `404` si no existe. | — |
| PATCH | `/api/v1/institutions/me` | Actualiza (parcialmente) la marca de la propia institución del actor — `logo_url`/`primary_color`/`accent_color` (Fase 26). Siempre usa `institution_id` de la sesión, nunca un ID de la URL. `422` si un color no es hex de 6 dígitos o el logo no es http(s). Incluir `logo_url` limpia un logo subido (Fase 29), si había uno. | `settings:manage` |
| POST | `/api/v1/institutions/me/logo` | Sube un logo real (Fase 29, multipart) — JPG/PNG hasta 2MB, validado por magic bytes real. Reemplaza cualquier `logo_url` pegada a mano. `400` si el contenido no es una imagen válida o supera el tamaño. | `settings:manage` |
| GET | `/api/v1/institutions/logo/download/{token}` | Descarga el logo subido vía URL firmada de corta duración — pública a propósito (sin sesión), para que se pueda mostrar en pantallas sin autenticar. `404` si el token es inválido/venció o el archivo no existe. | — |

Autenticación: cookie `session_id` (httpOnly, `Secure` fuera de desarrollo,
`SameSite=Lax`) respaldada por una sesión opaca en Redis — nunca JWT en el
navegador (ver ARCHITECTURE.md). RBAC: `app.core.deps.require_permission(code)`
evalúa el permiso del rol contra la base de datos en cada request.

| Método | Ruta | Descripción | Permiso |
|---|---|---|---|
| POST | `/api/v1/students` | Crear estudiante (arranca en estado `PREINSCRITO`). | `students:write` |
| GET | `/api/v1/students` | Buscar/listar, paginado. Filtros: `q` (nombre/documento), `status`, `min_age`, `max_age`. Un acudiente solo ve a sus hijos. | `students:read` |
| GET | `/api/v1/students/{id}` | Detalle (incluye edad calculada). `404` si no existe **o** si el acudiente no está vinculado — nunca `403`, para no confirmar que el recurso existe. | `students:read` |
| PATCH | `/api/v1/students/{id}` | Editar datos (no el estado). | `students:write` |
| POST | `/api/v1/students/{id}/status` | Cambiar de estado según la máquina de estados (`app.domain.students`); `400` si la transición no es válida. | `students:write` |
| DELETE | `/api/v1/students/{id}` | Soft delete — solo permitido si el estudiante sigue en `PREINSCRITO` (sin historial). | `students:write` |

`students:read` lo tienen tanto Director como Padre; la diferencia de alcance
(todos los estudiantes vs. solo los hijos vinculados) la decide
`user_can_view_student`/el filtro de `guardian_id` en
`app.services.authorization` — nunca el permiso por sí solo.

| Método | Ruta | Descripción | Permiso |
|---|---|---|---|
| POST | `/api/v1/guardians` | Crear acudiente (busca por documento antes de duplicar — `409` si ya existe). | `guardians:write` |
| GET | `/api/v1/guardians` | Buscar/listar, paginado. Filtro `q` (nombre/documento). | `guardians:read` |
| GET | `/api/v1/guardians/{id}` | Detalle. | `guardians:read` |
| PATCH | `/api/v1/guardians/{id}` | Editar datos. | `guardians:write` |
| POST | `/api/v1/guardians/{id}/create-account` | Envía el enlace de activación (correo de desarrollo por ahora — ver Fase 12). `400` si ya tiene cuenta o no tiene correo. | `guardians:write` |
| GET | `/api/v1/guardians/me` | El propio perfil del acudiente autenticado. | `guardians:read_self` |
| PATCH | `/api/v1/guardians/me` | Editar el propio perfil. | `guardians:write_self` |
| GET | `/api/v1/students/{id}/guardians` | Acudientes vinculados a un estudiante (con su `relationship_type`/`is_primary_contact`/etc). | `students:read` (+ anti-IDOR) |
| POST | `/api/v1/students/{id}/guardians` | Vincular un acudiente existente a un estudiante. `409` si ya estaba vinculado. | `guardians:write` |
| DELETE | `/api/v1/students/{id}/guardians/{guardian_id}` | Desvincular. | `guardians:write` |
| GET | `/api/v1/students/{id}/enrollments` | Historial de matrículas del estudiante, un registro por año académico. | `enrollments:read` (+ anti-IDOR) |

Configuración académica (`academic:read`/`academic:write` — sin paginación,
son catálogos chicos: unas pocas decenas de filas como mucho):

| Método | Ruta | Descripción |
|---|---|---|
| POST/GET | `/api/v1/academic-years` | Crear/listar años académicos. `409` si el año ya existe. |
| POST | `/api/v1/academic-years/{id}/set-current` | Marca ese año como el actual — desmarca cualquier otro. |
| POST/GET | `/api/v1/academic-years/{id}/periods` | Crear/listar periodos de un año (no se asume que sean 4 — sección 21). |
| POST/GET | `/api/v1/grades` | Crear/listar grados. `409` si el nombre ya existe. |
| PATCH | `/api/v1/grades/{id}` | Editar (incluye activar/desactivar). |
| POST/GET | `/api/v1/courses` | Crear/listar cursos (filtros `academic_year_id`/`grade_id`). `409` si el nombre ya existe para ese grado+año. |
| PATCH | `/api/v1/courses/{id}` | Editar (incluye activar/desactivar). |
| POST/GET | `/api/v1/document-types` | Crear/listar tipos de documento requeridos para matrícula (sección 14). |
| PATCH | `/api/v1/document-types/{id}` | Editar (obligatorio/opcional, activar/desactivar). |

Matrículas (`enrollments:read`/`enrollments:write`):

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/enrollments` | Matricular un estudiante en un curso de un año. Arranca en `PRE_MATRICULA`. `409` si el curso no es de ese año o si ya existe una matrícula para ese estudiante+año. Crea automáticamente el checklist de documentos requeridos. |
| GET | `/api/v1/enrollments` | Buscar/listar, paginado (filtros `academic_year_id`/`course_id`/`status`). Un acudiente solo ve las de sus hijos. |
| GET | `/api/v1/enrollments/{id}` | Detalle. Mismo anti-IDOR que estudiantes (`404`, no `403`). |
| POST | `/api/v1/enrollments/{id}/status` | Cambiar de estado (`app.domain.enrollments`); confirmar como `MATRICULADO` también avanza al estudiante de `PREINSCRITO` a `MATRICULADO`. |
| GET | `/api/v1/enrollments/{id}/documents` | Checklist de documentos de esa matrícula. |
| POST | `/api/v1/enrollments/{id}/documents/{document_type_id}/status` | Cambiar el estado de un documento (`PENDIENTE`/`SUBIDO`/`APROBADO`/`RECHAZADO`). La subida real del archivo asociado (no solo el estado) queda para cuando la matrícula lo requiera explícitamente — hoy los boletines (Fase 9) ya suben archivos reales; documentos de matrícula reutilizan el mismo storage cuando haga falta. |
| GET | `/api/v1/students/{id}/enrollments` | Historial de matrículas del estudiante, una por año académico. Mismo anti-IDOR que estudiantes. |

Mensualidades/Pagos/Cartera (`payments:read`/`payments:write`/`payments:void`
— política de mora: solo aviso, sin bloqueo automático, ver decisión
aprobada en ARCHITECTURE.md):

| Método | Ruta | Descripción |
|---|---|---|
| POST/GET | `/api/v1/payment-concepts` | Crear/listar conceptos de cobro (matrícula, mensualidad, otro). |
| POST | `/api/v1/charges` | Generar una mensualidad para un estudiante+matrícula+concepto. Arranca en `PENDIENTE` con saldo completo. |
| GET | `/api/v1/charges` | Buscar/listar, paginado (filtro `status`). Un acudiente solo ve las de sus hijos. Cada item trae `balance`/`paid` ya calculados. |
| GET | `/api/v1/charges/{id}` | Detalle. Mismo anti-IDOR que estudiantes/matrículas. |
| POST | `/api/v1/charges/{id}/payments` | Registrar un pago. `400` si el monto excede el saldo pendiente o si la mensualidad está anulada. Recalcula el estado (`PAGADA`/`PARCIAL`). |
| POST | `/api/v1/charges/{id}/payments/{payment_id}/void` | Anular un pago (requiere motivo). Nunca borra el registro — recalcula el saldo/estado. |
| POST | `/api/v1/charges/{id}/adjustments` | Agregar descuento o recargo (monto fijo XOR porcentaje, nunca ambos). |
| POST | `/api/v1/charges/{id}/cancel` | Anular la mensualidad completa (requiere motivo). `400` si ya está pagada. |
| POST | `/api/v1/charges/refresh-overdue` | Recalcula el estado de todas las mensualidades abiertas de la institución (ej. `PENDIENTE`→`VENCIDA` al pasar el periodo de gracia). Sin scheduler todavía — se dispara a mano hasta la Fase 17. |
| GET | `/api/v1/students/{id}/charges` | Estado de cuenta del estudiante: todas sus mensualidades con `balance`/`paid`/estado ya calculados. Mismo anti-IDOR que estudiantes/matrículas. |

Boletines (`reports:read`/`reports:write` — Fase 9, storage local en volumen Docker
hoy, adaptador `FileStorage` listo para Oracle Object Storage en Fase 16):

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/reports` (multipart) | Sube un boletín (`student_id`/`academic_year_id`/`academic_period_id` + `file`). Valida tamaño (máx. 10MB) y contenido real por magic bytes (PDF/JPEG/PNG, no solo extensión/MIME declarado). Si ya existe boletín para esa combinación, crea una nueva versión — nunca sobreescribe. |
| GET | `/api/v1/reports/{id}/download-url` | Emite una URL de descarga firmada y de corta duración (10 min por defecto) tras validar autorización (mismo anti-IDOR: `404`, no `403`). |
| GET | `/api/v1/reports/download/{token}` | Descarga el archivo real. Sin sesión/cookie a propósito — la autorización ya se validó al emitir la URL; el token firmado (HMAC, con expiración) es la única credencial, igual que una URL prefirmada de Object Storage. |
| GET | `/api/v1/students/{id}/reports` | Historial de boletines del estudiante, todas las versiones. Mismo anti-IDOR que estudiantes. |

Dashboard (`dashboard:read` — solo Director; sección 4 del requerimiento
reserva el dashboard administrativo completo a ese rol, un padre nunca ve
indicadores agregados de toda la institución):

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/v1/dashboard/summary` | Indicadores en vivo, recalculados en cada request (nunca cacheados/desincronizables): estudiantes por estado y total "activos" (`MATRICULADO`/`ACTIVO`), matrículas por estado del año académico marcado como actual, cartera (saldo total abierto, saldo y cantidad en mora reutilizando la misma política de mora de la Fase 8) e ingresos del mes en curso (pagos activos, excluye anulados). |

Eventos (`events:read`/`events:write` — Fase 12). Visibilidad de tres
niveles (`PUBLICO`/`SOLO_PADRES`/`CURSOS_ESPECIFICOS`): un Director ve
siempre todo; un acudiente ve `PUBLICO` sin excepción, `SOLO_PADRES` en
cuanto tiene un `Guardian` vinculado, y `CURSOS_ESPECIFICOS` solo si tiene
un hijo matriculado en alguno de los cursos listados (`404`, no `403`, si
no puede verlo — mismo principio anti-BOLA del resto del sistema):

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/events` | Crear un evento. `course_ids` es obligatorio si `visibility=CURSOS_ESPECIFICOS`, y prohibido en cualquier otro caso (`422`). |
| GET | `/api/v1/events` | Listar, filtrado por la visibilidad real del usuario (filtro opcional `status`). |
| GET | `/api/v1/events/{id}` | Detalle. |
| PATCH | `/api/v1/events/{id}` | Editar título/descripción/fecha/hora/lugar. |
| POST | `/api/v1/events/{id}/status` | Cambiar de estado (`app.domain.events`): `PROGRAMADO`→`CANCELADO`/`FINALIZADO`, ambos terminales. |

Mensajería básica (`messaging:read`/`messaging:write` — Fase 12). Un
acudiente solo puede hablar con dirección, nunca con otro acudiente; un
Director ve y responde **todas** las conversaciones de la institución,
incluidas las que existían antes de que ese Director se creara (no se
guarda una lista fija de participantes del lado de dirección, ver
ARCHITECTURE.md):

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/conversations` | Solo un acudiente. Idempotente: si ya tiene una conversación con dirección, la reutiliza en vez de crear un hilo nuevo. `409` si la institución no tiene ningún Director configurado. |
| GET | `/api/v1/conversations` | Un acudiente ve solo la suya; un Director ve todas. |
| GET | `/api/v1/conversations/{id}` | Detalle, con `unread_count` para el usuario actual. |
| GET | `/api/v1/conversations/{id}/messages` | Mensajes paginados, más recientes primero. |
| POST | `/api/v1/conversations/{id}/messages` | Enviar un mensaje. |
| POST | `/api/v1/conversations/{id}/read` | Marca todos los mensajes no leídos de esa conversación como leídos por el usuario actual. |

Galería (`gallery:read`/`gallery:write` — Fase 12). Misma regla de
visibilidad de tres niveles que Eventos, aplicada a álbumes
(`AlbumPrivacy`) — nunca fotos de menores públicas por defecto (decisión
aprobada en FASE 0/sección 15). Solo fotos en esta fase (JPG/PNG, máx.
15MB); el video queda fuera hasta que se decida explícitamente ampliar el
alcance:

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/albums` | Crear un álbum. Misma validación de `course_ids` que Eventos. |
| GET | `/api/v1/albums` | Listar, filtrado por visibilidad real. |
| GET | `/api/v1/albums/{id}` | Detalle. |
| GET | `/api/v1/albums/{id}/media` | Listar fotos del álbum. |
| POST | `/api/v1/albums/{id}/media` (multipart) | Sube una foto. Valida tamaño y contenido real por magic bytes (solo JPG/PNG). |
| GET | `/api/v1/albums/{id}/media/{media_id}/download-url` | URL de descarga firmada, mismo patrón que boletines pero con su propio salt (`MEDIA_DOWNLOAD_SALT`) — un token de galería no sirve para descargar un boletín ni viceversa. |
| GET | `/api/v1/media/download/{token}` | Descarga real. Sin sesión/cookie a propósito, igual que boletines. |

Usuarios, roles y auditoría (`users:manage`/`audit:read` — Fase 19, ambos
permisos reservados a DIRECTOR desde la Fase 4; resuelve el hueco operativo
que quedó documentado tras la Fase 14. La edición de permisos por rol se
agrega en la Fase 20 — ver CHANGELOG.md):

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/users/invite` | Invita una cuenta DIRECTOR o DOCENTE por correo. Nunca PADRE (tiene su propio flujo vía `Guardian`) ni ESTUDIANTE. Enlace de activación de un solo uso (48h), nunca una contraseña temporal. |
| POST | `/api/v1/auth/activate-staff-account` | Equivalente a `/auth/activate-account` pero para estas cuentas — token firmado con un salt distinto (`staff-account-activation`), un token de acudiente nunca sirve aquí ni viceversa. |
| GET | `/api/v1/users` | Lista paginada de la institución. |
| POST | `/api/v1/users/{id}/status` | Activar/desactivar/bloquear. `400` si el Director intenta cambiar el estado de su propia cuenta (evita que se deje sin acceso por accidente). |
| GET | `/api/v1/roles` | Roles con sus permisos. |
| PUT | `/api/v1/roles/{id}/permissions` | Reemplaza la lista de permisos de un rol (Fase 20). `400` si algún código de permiso no existe, o si el cambio dejaría el sistema sin ningún rol con `users:manage` (nadie podría volver a gestionar usuarios ni deshacer el propio cambio). |
| GET | `/api/v1/audit-logs` | Lista paginada, filtrable por `action`/`resource_type`. |

## Grupos de endpoints planeados (se implementan por fase)

```text
/api/v1/settings                                                                                                  (sin fase asignada)
```

Este archivo se actualiza a medida que cada grupo de endpoints se implementa
realmente — no adelantar aquí contratos que todavía no existen en el código.

**Nota**: gestión de usuarios/roles/auditoría (antes en este mismo bloque,
sin fase asignada desde la Fase 14) ya está implementada — ver la tabla de
arriba. Queda pendiente, todavía sin fase asignada, un endpoint para editar
configuración institucional más allá de lo que ya cubre
`app.repositories.settings` internamente (política de mora, etc., hoy solo
editable directamente en la base de datos).
