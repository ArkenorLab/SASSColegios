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
| POST | `/api/v1/auth/reset-password` | Restablece la contraseña con el token de un solo uso. | — |
| POST | `/api/v1/auth/activate-account` | El acudiente define su propia contraseña con el enlace de activación (nunca una contraseña temporal). | — |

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

## Grupos de endpoints planeados (se implementan por fase)

```text
/api/v1/grades  /courses  /academic-years  /academic-periods                                                     (Fase 7)
/api/v1/enrollments      + /enrollments/{id}/documents                                                            (Fase 7)
/api/v1/charges          (mensualidades) + /charges/{id}/payments + /charges/{id}/discounts                       (Fase 8)
/api/v1/reports          (boletines)                                                                              (Fase 9)
/api/v1/events                                                                                                    (Fase 12)
/api/v1/conversations    + /conversations/{id}/messages                                                           (Fase 12)
/api/v1/albums           + /albums/{id}/media                                                                     (Fase 12)
/api/v1/users  /roles  /permissions  /audit-logs  /settings                                                       (Fase 14)
```

Este archivo se actualiza a medida que cada grupo de endpoints se implementa
realmente — no adelantar aquí contratos que todavía no existen en el código.
