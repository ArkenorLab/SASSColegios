# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Unreleased]

### Added

- Análisis y arquitectura de FASE 0 (roles, MVP, modelo de datos, seguridad,
  privacidad de datos de menores, stack, roadmap).
- Esqueleto del monolito modular backend (FastAPI): estructura de carpetas
  `api/services/repositories/domain/infrastructure/db/core`, `/health` y `/ready`.
- Esqueleto del frontend (Next.js 16 + TypeScript + Tailwind v4) con landing
  placeholder.
- Docker Compose base/dev/prod, configuración de NGINX como reverse proxy.
- Documentación base: `ARCHITECTURE.md`, `DATABASE.md`, `API.md`,
  `SECURITY.md`, `DEPLOYMENT.md`, `CONTRIBUTING.md`.
- CI (GitHub Actions): lint, type-check, tests y build multi-arch (amd64/arm64)
  para backend y frontend.
- Fase 3 — Base de datos: 33 tablas (SQLAlchemy 2.0), migración inicial con
  Alembic (patrón async, aplicada automáticamente al arrancar el backend),
  seed de desarrollo idempotente (`scripts/seed.py`), hashing de contraseñas
  con Argon2 (`app/core/security.py`). CI ahora aplica/revierte migraciones y
  corre el seed contra un Postgres real en cada push.
- Fase 4 — Auth/RBAC: sesiones opacas en Redis (no JWT) con cookie httpOnly,
  login/logout/me/change-password/forgot-password/reset-password, bloqueo de
  cuenta tras intentos fallidos, invalidación de todas las sesiones al
  cambiar contraseña, auditoría de cada intento de login/logout/cambio de
  contraseña, y `require_permission()` como dependencia RBAC evaluada contra
  la base de datos. Adaptador de email de desarrollo (`ConsoleEmailSender`)
  para probar el flujo de recuperación de contraseña sin proveedor real
  todavía. 20 tests (unit + integración contra Postgres/Redis reales).
- Fase 5 — Estudiantes: CRUD completo, máquina de estados (`app.domain.
  students`), soft delete (solo para `PREINSCRITO` sin historial), búsqueda
  paginada (nombre/documento/estado/rango de edad), edad calculada
  automáticamente. Primera implementación real de la protección anti-IDOR/
  BOLA (`user_can_view_student`): un acudiente solo ve a sus propios hijos.
- Fase 6 — Padres/Acudientes: CRUD de acudientes (con búsqueda por documento
  antes de duplicar), vínculo N:N estudiante↔acudiente
  (`relationship_type`/`is_primary_contact`/`financial_responsible`/
  `can_pickup`), y el flujo completo de alta de cuenta por enlace de
  activación de un solo uso (48h) — el acudiente define su propia
  contraseña, nunca una temporal generada por el sistema. Permisos nuevos
  `guardians:read_self`/`guardians:write_self` para que un acudiente
  consulte/edite su propio perfil sin poder ver el de otros. Test de
  extremo a extremo que amarra las Fases 4/5/6: crear estudiante y
  acudiente → vincularlos → activar cuenta → login → el acudiente ve
  exactamente a su hijo, nada más.
- Fase 7 — Estructura académica y Matrículas: CRUD de años académicos (con
  "año actual" único), periodos configurables (no se asume que sean 4 —
  sección 21), grados y cursos activables/desactivables, tipos de documento
  requeridos para matrícula. Módulo de Matrículas con máquina de estados
  (`app.domain.enrollments`) que además sincroniza el estado del estudiante
  (confirmar `MATRICULADO` avanza al estudiante de `PREINSCRITO`), checklist
  automático de documentos requeridos al matricular, historial de matrículas
  por estudiante, y el mismo anti-IDOR de estudiantes aplicado a matrículas.

### Fixed

- Fase 5: corregido un bug de autorización encontrado por los propios tests
  antes de mergear — `user_can_view_student` decidía el alcance por si
  existía un `Guardian` vinculado en vez de por el rol de la cuenta, dejando
  sin querer acceso total a cualquier cuenta PADRE todavía no vinculada. Ver
  SECURITY.md, sección "Incidente detectado en la Fase 5".
