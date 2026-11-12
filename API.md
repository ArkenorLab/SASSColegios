# API — Happy Face

REST versionada bajo `/api/v1`. Convenciones: paginación (`page`/`page_size`),
filtros/búsqueda por query params, errores consistentes
(`{code, message, details}` + status HTTP correcto), DTOs de entrada/salida
separados de los modelos ORM (evita mass assignment), rate limiting en
endpoints de auth y de descarga de archivos.

## Implementado hoy

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Liveness — el proceso está vivo |
| GET | `/ready` | Readiness — valida conexión a PostgreSQL y Redis |
| POST | `/api/v1/auth/login` | Autentica y crea sesión opaca en Redis |
| POST | `/api/v1/auth/logout` | Invalida la sesión actual |
| GET | `/api/v1/auth/me` | Datos del usuario autenticado |
| POST | `/api/v1/auth/activate` | Activa cuenta con token de un solo uso |
| POST | `/api/v1/auth/forgot-password` | Solicita restablecimiento de contraseña |
| POST | `/api/v1/auth/reset-password` | Restablece contraseña con token |
| POST | `/api/v1/auth/change-password` | Cambia contraseña de usuario autenticado |
| POST | `/api/v1/students` | Crear estudiante |
| GET | `/api/v1/students` | Listar estudiantes con paginación y búsqueda |
| GET | `/api/v1/students/{id}` | Obtener estudiante por ID |
| PUT | `/api/v1/students/{id}` | Actualizar estudiante |
| DELETE | `/api/v1/students/{id}` | Soft delete de estudiante |
| POST | `/api/v1/guardians` | Crear padre/acudiente |
| GET | `/api/v1/guardians` | Listar padres/acudientes con paginación y búsqueda |
| GET | `/api/v1/guardians/{id}` | Obtener padre/acudiente por ID |
| PUT | `/api/v1/guardians/{id}` | Actualizar padre/acudiente |
| DELETE | `/api/v1/guardians/{id}` | Soft delete de padre/acudiente |
| POST | `/api/v1/guardians/{id}/students` | Vincular estudiante al tutor |
| GET | `/api/v1/guardians/{id}/students` | Obtener estudiantes del tutor |
| POST | `/api/v1/guardians/{id}/user-account` | Crear cuenta de usuario para el tutor |
| POST | `/api/v1/academic/years` | Crear año académico |
| GET | `/api/v1/academic/years` | Listar años académicos |
| GET | `/api/v1/academic/years/{id}` | Obtener año académico |
| PUT | `/api/v1/academic/years/{id}` | Actualizar año académico |
| DELETE | `/api/v1/academic/years/{id}` | Soft delete año académico |
| POST | `/api/v1/academic/grades` | Crear grado |
| GET | `/api/v1/academic/grades` | Listar grados |
| GET | `/api/v1/academic/grades/{id}` | Obtener grado |
| PUT | `/api/v1/academic/grades/{id}` | Actualizar grado |
| DELETE | `/api/v1/academic/grades/{id}` | Soft delete grado |
| POST | `/api/v1/academic/courses` | Crear curso |
| GET | `/api/v1/academic/courses` | Listar cursos (filtro opcional por grado/año) |
| GET | `/api/v1/academic/courses/{id}` | Obtener curso |
| PUT | `/api/v1/academic/courses/{id}` | Actualizar curso |
| DELETE | `/api/v1/academic/courses/{id}` | Soft delete curso |
| POST | `/api/v1/academic/periods` | Crear período académico |
| GET | `/api/v1/academic/periods` | Listar períodos (filtro opcional por año) |
| GET | `/api/v1/academic/periods/{id}` | Obtener período |
| PUT | `/api/v1/academic/periods/{id}` | Actualizar período |
| DELETE | `/api/v1/academic/periods/{id}` | Soft delete período |
| POST | `/api/v1/enrollments/document-types` | Crear tipo de documento |
| GET | `/api/v1/enrollments/document-types` | Listar tipos de documento |
| POST | `/api/v1/enrollments` | Crear matrícula |
| GET | `/api/v1/enrollments` | Listar matrículas con filtros |
| GET | `/api/v1/enrollments/{id}` | Obtener matrícula |
| PUT | `/api/v1/enrollments/{id}` | Actualizar matrícula |
| DELETE | `/api/v1/enrollments/{id}` | Soft delete matrícula |
| POST | `/api/v1/enrollments/{id}/documents` | Subir documento de matrícula |
| GET | `/api/v1/enrollments/{id}/documents` | Listar documentos de matrícula |
| POST | `/api/v1/charges` | Crear mensualidad |
| GET | `/api/v1/charges` | Listar mensualidades |
| GET | `/api/v1/charges/{id}` | Obtener mensualidad |
| PUT | `/api/v1/charges/{id}` | Actualizar mensualidad |
| DELETE | `/api/v1/charges/{id}` | Soft delete mensualidad |
| POST | `/api/v1/charges/{id}/payments` | Registrar pago |
| GET | `/api/v1/charges/payments` | Listar pagos |
| GET | `/api/v1/charges/payments/{id}` | Obtener pago |
| PUT | `/api/v1/charges/payments/{id}` | Actualizar pago |
| DELETE | `/api/v1/charges/payments/{id}` | Soft delete pago |
| POST | `/api/v1/charges/{id}/adjustments` | Agregar descuento/recargo |
| GET | `/api/v1/charges/{id}/adjustments` | Listar descuentos/recargos |
| GET | `/api/v1/charges/cartera` | Estado de cartera por estudiante |
| POST | `/api/v1/reports` | Subir boletín (archivo) |
| GET | `/api/v1/reports` | Listar boletines |
| GET | `/api/v1/reports/{id}` | Obtener metadatos de boletín |
| GET | `/api/v1/reports/{id}/download` | URL firmada para descarga |
| PUT | `/api/v1/reports/{id}` | Actualizar boletín |
| DELETE | `/api/v1/reports/{id}` | Soft delete boletín |
| GET | `/api/v1/dashboard` | Indicadores del dashboard |
| POST | `/api/v1/events` | Crear evento |
| GET | `/api/v1/events` | Listar eventos |
| GET | `/api/v1/events/{id}` | Obtener evento |
| PUT | `/api/v1/events/{id}` | Actualizar evento |
| POST | `/api/v1/conversations` | Crear conversación |
| GET | `/api/v1/conversations` | Listar conversaciones del usuario |
| GET | `/api/v1/conversations/{id}/messages` | Listar mensajes |
| POST | `/api/v1/conversations/{id}/messages` | Enviar mensaje |
| POST | `/api/v1/albums` | Crear álbum |
| GET | `/api/v1/albums` | Listar álbumes |
| POST | `/api/v1/albums/{id}/media` | Agregar foto/video |
| GET | `/api/v1/albums/{id}/media` | Listar multimedia del álbum |

## Seguridad (Fase 14)

- `SecurityMiddleware` en `backend/app/core/security_middleware.py`:
  - Headers de seguridad: `X-Content-Type-Options`, `X-Frame-Options`,
    `Referrer-Policy`, `Permissions-Policy`, `Strict-Transport-Security`
  - Rate limiting en memoria por IP y endpoint (complementa NGINX)
  - Registro de auditoría de cada request (IP, user-agent, resultado)

## Grupos de endpoints planeados (se implementan por fase)

```text
/api/v1/auth            login, logout, refresh-session, forgot-password, reset-password, activate-account, me   (Fase 4 ✅ implementado)
/api/v1/students         + /students/{id}/guardians                                                              (Fase 5)
/api/v1/guardians                                                                                                 (Fase 6)
/api/v1/grades  /courses  /academic-years  /academic-periods                                                     (Fase 7)
/api/v1/enrollments      + /enrollments/{id}/documents                                                            (Fase 7)
/api/v1/charges          (mensualidades) + /charges/{id}/payments + /charges/{id}/discounts                       (Fase 8)
/api/v1/reports          (boletines)                                                                              (Fase 9 ✅ implementado)
/api/v1/dashboard          (indicadores)                                                                          (Fase 10 ✅ implementado)
/api/v1/events             + /conversations + /albums                                                             (Fase 12 ✅ implementado)
/api/v1/users  /roles  /permissions  /audit-logs  /settings                                                       (Fase 4/14)
Security headers + rate limiting + auditoría                                                                       (Fase 14 ✅ implementado)
```

Este archivo se actualiza a medida que cada grupo de endpoints se implementa
realmente — no adelantar aquí contratos que todavía no existen en el código.
