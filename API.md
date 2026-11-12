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

## Grupos de endpoints planeados (se implementan por fase)

```text
/api/v1/auth            login, logout, refresh-session, forgot-password, reset-password, activate-account, me   (Fase 4)
/api/v1/students         + /students/{id}/guardians                                                              (Fase 5)
/api/v1/guardians                                                                                                 (Fase 6)
/api/v1/grades  /courses  /academic-years  /academic-periods                                                     (Fase 7)
/api/v1/enrollments      + /enrollments/{id}/documents                                                            (Fase 7)
/api/v1/charges          (mensualidades) + /charges/{id}/payments + /charges/{id}/discounts                       (Fase 8)
/api/v1/reports          (boletines)                                                                              (Fase 9)
/api/v1/events                                                                                                    (Fase 12)
/api/v1/conversations    + /conversations/{id}/messages                                                           (Fase 12)
/api/v1/albums           + /albums/{id}/media                                                                     (Fase 12)
/api/v1/users  /roles  /permissions  /audit-logs  /settings                                                       (Fase 4/14)
```

Este archivo se actualiza a medida que cada grupo de endpoints se implementa
realmente — no adelantar aquí contratos que todavía no existen en el código.
