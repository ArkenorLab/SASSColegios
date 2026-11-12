# Base de datos — Happy Face

**Estado**: Fase 3 completada. Modelo definitivo implementado con SQLAlchemy 2.0 async,
migraciones Alembic (`001_initial_schema`) y script de seeds con datos ficticios.

## Conexión

- Variable de entorno: `DATABASE_URL` (formato `postgresql+asyncpg://usuario:password@host:5432/basededatos`)
- Motor: SQLAlchemy 2.0 async + `asyncpg`, configurado en `backend/app/db/session.py`
- ORM base: `app.db.models.Base`
- Desarrollo: contenedor `postgres` de `docker-compose.dev.yml`
- Producción: base de datos y rol dedicados dentro de la instancia Postgres
  ya existente en el VPS (compartida con otra aplicación) — ver `DEPLOYMENT.md`
- Migraciones: Alembic en `backend/alembic/` con versiones en
  `backend/alembic/versions/`

## Reglas de integridad (Fase 3)

- Ninguna tabla de negocio permite `DELETE` físico de estudiantes o
  matrículas: siempre estado + `deleted_at` (soft delete).
- Toda tabla de negocio incluye `institution_id` desde el día uno (preparación
  multi-institución de bajo costo, sin construir esa funcionalidad todavía).
- `student_guardians` es la única fuente de verdad para decidir si un padre
  puede acceder a un estudiante — nunca se infiere por apellido ni por un
  parámetro de la URL.
- `audit_logs` no usa soft delete: es el registro inmutable de verdad.

## Modelo de datos implementado

### Tablas

| Tabla | Descripción |
|-------|-------------|
| `institutions` | Institución (guardería / colegio). Single-tenant por ahora. |
| `roles` | Roles del sistema: director, padre, docente, estudiante. |
| `permissions` | Permisos atómicos (ej. `students:read`, `payments:write`). |
| `role_permissions` | N a M entre roles y permisos (RBAC). |
| `users` | Cuentas de persona (director, docente, padre, estudiante). |
| `students` | Estudiantes. Soft delete. Estados: preinscrito, matriculado, activo, suspendido, retirado, graduado. |
| `guardians` | Padres / acudientes. Una cuenta de usuario por acudiente. |
| `student_guardians` | Relación estudiantes ↔ tutores (fuente de verdad de acceso). |
| `academic_years` | Años académicos (ej. 2027). |
| `academic_periods` | Períodos dentro de un año (configurable: 2, 3, 4...). |
| `grades` | Grados configurables (no hardcodeados): Párvulo, Jardín, Primero, etc. |
| `courses` | Grupos dentro de un grado y año (ej. Primero A). |
| `enrollments` | Matrículas. Estados: pre_matricula, pendiente, matriculado, cancelado, retirado. |
| `document_types` | Tipos de documento requeridos para matrícula (configurables: obligatorio/opcional). |
| `enrollment_documents` | Documentos subidos por matrícula. |
| `tuition_charges` | Mensualidades. Estados: pendiente, pagada, vencida, parcial, anulada. |
| `payments` | Pagos contra una mensualidad. |
| `discounts_surcharges` | Descuentos y recargos aplicados a una mensualidad. |
| `reports` | Boletines por estudiante y período académico. |
| `conversations` | Conversaciones de mensajería. |
| `conversation_participants` | Participantes de una conversación. |
| `messages` | Mensajes dentro de una conversación. |
| `albums` | Álbumes de fotos/videos. |
| `media` | Fotos y videos dentro de un álbum. |
| `audit_logs` | Registro inmutable de acciones (login, pagos, anulaciones, etc.). |
| `settings` | Configuración clave-valor por institución. |

### Relaciones principales

```text
institutions (1) ──< academic_years (1) ──< academic_periods
institutions (1) ──< grades (1) ──< courses >── (1) academic_years
students (1) >──< guardians   [vía student_guardians]
guardians (0..1) ── (1) users   [una cuenta por acudiente]
users (1) ── (1) roles ──< role_permissions >── permissions
students (1) ──< enrollments >── (1) courses
enrollments (1) ──< enrollment_documents >── (1) document_types
students (1) ──< tuition_charges ──< payments
tuition_charges (1) ──< discounts_surcharges
students (1) ──< reports >── (1) academic_periods
institutions (1) ──< conversations ──< messages
institutions (1) ──< albums ──< media
users (N) ──< conversation_participants >── (1) conversations
(*) ──< audit_logs
institutions (1) ──< settings
```

## Comandos

```bash
# Crear migración automática (detecta cambios en modelos)
cd backend
alembic revision --autogenerate -m "descripcion_cambios"

# Aplicar migraciones a la base de datos
alembic upgrade head

# Revertir a una revisión específica
alembic downgrade -1

# Ejecutar seeds (datos ficticios de desarrollo)
python -m scripts.seed
```

## Seeds

El script `backend/scripts/seed.py` crea:
- 1 institución (Happy Face)
- 4 roles (director, padre, docente, estudiante) con permisos RBAC
- 1 año académico (2027) con 4 períodos
- 15 grados (párvulo a undécimo) con cursos A y B para preescolar
- Datos ficticios únicamente — nunca datos reales de menores

## Notas

- Nunca commitear `.env` con credenciales reales.
- Las migraciones deben ejecutarse como parte del deployment (ver `DEPLOYMENT.md`).
- En producción, `DATABASE_URL` apunta a la instancia Postgres compartida del VPS.