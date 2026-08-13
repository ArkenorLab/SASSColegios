# Base de datos — Happy Face

**Estado**: implementado (Fase 3). 33 tablas, migración inicial en
`backend/migrations/versions/`, seed de desarrollo en `backend/scripts/seed.py`.

## Conexión

- Variable de entorno: `DATABASE_URL` (formato `postgresql+asyncpg://usuario:password@host:5432/basededatos`)
- Motor: SQLAlchemy 2.0 async + `asyncpg`, configurado en `backend/app/db/session.py`
- Desarrollo: contenedor `postgres` de `docker-compose.dev.yml`
- Producción: base de datos y rol dedicados dentro de la instancia Postgres
  ya existente en el VPS (compartida con otra aplicación) — ver `DEPLOYMENT.md`

## Migraciones

Alembic, patrón async oficial (`backend/migrations/env.py`). Se aplican
automáticamente al arrancar el contenedor backend (`docker-entrypoint.sh`
corre `alembic upgrade head` antes de levantar uvicorn) — nunca a mano contra
producción.

```bash
# Generar una migración nueva después de cambiar un modelo
docker compose exec backend alembic revision --autogenerate -m "descripción"

# Aplicar manualmente (normalmente no hace falta: el entrypoint ya lo hace)
docker compose exec backend alembic upgrade head

# Revertir la última migración
docker compose exec backend alembic downgrade -1
```

Los modelos usan `Enum(..., native_enum=False, create_constraint=True)` en
vez de tipos `ENUM` nativos de Postgres: el valor se guarda como `VARCHAR` con
un `CHECK` constraint. Se eligió así a propósito — un `ENUM` nativo requiere
`ALTER TYPE` fuera de una transacción normal para agregar valores nuevos, lo
que complica migraciones futuras cuando se agreguen estados (ej. al evolucionar
de guardería a colegio). Con `CHECK` constraint se gana la misma integridad a
nivel de base de datos sin ese costo.

## Seed de desarrollo

```bash
docker compose exec backend python -m scripts.seed
```

Idempotente (se puede correr varias veces sin duplicar filas). Crea:
institución Happy Face, los 4 roles con sus permisos, un usuario Director
(`director@happyface.internal` / `CambiarAhora123!`), año académico 2026 con 4
periodos, grados/curso de ejemplo, tipos de documento, un padre y un
estudiante vinculados, una matrícula, y dos mensualidades (una pagada, una
pendiente) para poder probar cartera/dashboard sin capturar nada a mano.

**Nunca correr este script, ni ningún dato ficticio parecido, contra la base
de producción** — ver `SECURITY.md`.

## Reglas de integridad

- `students` y `enrollments` usan soft delete (`deleted_at`) — nunca `DELETE`
  físico (`app/db/mixins.py::SoftDeleteMixin`).
- Toda tabla de negocio incluye `institution_id` (preparación multi-institución
  de bajo costo; todavía no existe UI para múltiples instituciones).
- `student_guardians` es la única fuente de verdad para decidir si un padre
  puede acceder a un estudiante — la Fase 4/5 nunca deben autorizar por
  coincidencia de apellido ni por un parámetro de la URL.
- Nombres de constraints explícitos vía `NAMING_CONVENTION` en
  `app/db/base.py`, para que Alembic autogenere nombres estables entre entornos.

## Entidades y relaciones (implementado)

```text
institutions (1) ──< academic_years (1) ──< academic_periods
institutions (1) ──< grades (1) ──< courses >── (1) academic_years
students (1) >──< guardians   [vía student_guardians: relationship_type, is_primary_contact, financial_responsible]
guardians (0..1) ── (1) users   [una cuenta por acudiente, una vez activada — Fase 6]
users (1) ── (1) roles ──< role_permissions >── permissions
students (1) ──< enrollments >── (1) courses            [unique(student_id, academic_year_id)]
enrollments (1) ──< enrollment_documents >── (1) document_types
payment_concepts (1) ──< tuition_charges (mensualidades) ──< payments
tuition_charges (1) ──< discounts_surcharges
students (1) ──< reports (boletines) >── (1) academic_periods   [unique(student_id, academic_period_id, version)]
institutions (1) ──< events >──< event_courses >── courses   [solo si visibility=CURSOS_ESPECIFICOS]
users (N) ──< conversation_participants >── (1) conversations ──< messages ──< message_reads
institutions (1) ──< albums ──< media ; albums ──< album_courses >── courses
institutions (1) ──< settings   [clave-valor, ej. "mora_policy"]
(*) ──< audit_logs   [user_id nullable, resource_type/resource_id genéricos]
```

Módulos de la app que consumen este esquema: ver `app/db/models/` (un archivo
por dominio: `institution.py`, `rbac.py`, `user.py`, `people.py`,
`enrollment.py`, `billing.py`, `academic.py`, `events.py`, `messaging.py`,
`notifications.py`, `media.py`, `audit.py`, `settings.py`).
