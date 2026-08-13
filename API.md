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

## Grupos de endpoints planeados (se implementan por fase)

```text
/api/v1/students/{id}/guardians                                                                                  (Fase 6)
/api/v1/guardians                                                                                                 (Fase 6)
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
