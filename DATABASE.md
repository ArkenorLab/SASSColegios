# Base de datos — Happy Face

**Estado**: esqueleto. El modelo definitivo, las migraciones Alembic y los
seeds de desarrollo se construyen en la **Fase 3**. Este documento por ahora
solo fija el boceto de entidades aprobado en FASE 0, para que sirva de
referencia al implementarlo.

## Conexión

- Variable de entorno: `DATABASE_URL` (formato `postgresql+asyncpg://usuario:password@host:5432/basededatos`)
- Motor: SQLAlchemy 2.0 async + `asyncpg`, configurado en `backend/app/db/session.py`
- Desarrollo: contenedor `postgres` de `docker-compose.dev.yml`
- Producción: base de datos y rol dedicados dentro de la instancia Postgres
  ya existente en el VPS (compartida con otra aplicación) — ver `DEPLOYMENT.md`

## Reglas de integridad (aplican desde la Fase 3)

- Ninguna tabla de negocio permite `DELETE` físico de estudiantes o
  matrículas: siempre estado + `deleted_at` (soft delete).
- Toda tabla de negocio incluye `institution_id` desde el día uno (preparación
  multi-institución de bajo costo, sin construir esa funcionalidad todavía).
- `student_guardians` es la única fuente de verdad para decidir si un padre
  puede acceder a un estudiante — nunca se infiere por apellido ni por un
  parámetro de la URL.

## Boceto de entidades y relaciones

```text
institutions (1) ──< academic_years (1) ──< academic_periods
institutions (1) ──< grades (1) ──< courses >── (1) academic_years
students (1) >──< guardians   [vía student_guardians: relationship_type, is_primary_contact, financial_responsible]
guardians (0..1) ── (1) users   [una cuenta por acudiente, una vez activada]
users (1) ── (1) roles ──< role_permissions >── permissions
students (1) ──< enrollments >── (1) courses
enrollments (1) ──< enrollment_documents >── (1) document_types
students (1) ──< tuition_charges (mensualidades) ──< payments
tuition_charges (1) ──< discounts_surcharges
students (1) ──< reports (boletines) >── (1) academic_periods
institutions (1) ──< events >──< courses
users (N) ──< conversation_participants >── (1) conversations ──< messages
institutions (1) ──< albums ──< media
(*) ──< audit_logs   [referencia polimórfica a cualquier entidad auditable]
```

Este boceto se refina y se convierte en migraciones reales en la Fase 3; los
nombres de tablas/columnas aquí son indicativos, no definitivos.
