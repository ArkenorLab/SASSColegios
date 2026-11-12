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
- **FASE 3 — Base de datos**: modelos ORM SQLAlchemy 2.0 en `backend/app/db/models.py`
  (21 tablas: institutions, roles, permissions, users, students, guardians,
  academic_years, grades, courses, academic_periods, enrollments, document_types,
  enrollment_documents, tuition_charges, payments, discounts_surcharges, reports,
  conversations, messages, albums, media, audit_logs, settings), configuración de
  Alembic (`backend/alembic/`), migración inicial `001_initial_schema`, script de
  seeds (`backend/scripts/seed.py`) y `DATABASE.md` actualizado con el modelo
  definitivo.
- **FASE 4 — Auth/RBAC**: utilidades de seguridad (`backend/app/core/security.py`
  con Argon2 y tokens seguros), esquemas Pydantic (`backend/app/schemas/auth.py`),
  servicio de sesiones opacas en Redis (`backend/app/services/session.py`),
  servicio de autenticación (`backend/app/services/auth.py` con login, logout,
  activación de cuenta, forgot/reset/change-password), endpoints REST
  (`backend/app/api/v1/auth.py`: `/auth/login`, `/auth/logout`, `/auth/me`,
  `/auth/activate`, `/auth/forgot-password`, `/auth/reset-password`,
  `/auth/change-password`), dependencias de FastAPI
  (`backend/app/api/dependencies.py`) y router v1 actualizado.
- **FASE 5 — Estudiantes**: esquemas Pydantic (`backend/app/schemas/students.py`),
  servicio de lógica de negocio (`backend/app/services/students.py` con CRUD,
  soft delete, búsqueda con paginación y filtros por nombre/documento/estado),
  endpoints REST (`backend/app/api/v1/students.py`:
  `POST/GET/PUT/DELETE /students`, `GET /students/{id}`) con protección RBAC,
  y dependencias de autenticación (`backend/app/api/dependencies.py`:
  `get_current_user`, `require_auth`, `require_permission`).
- **FASE 6 — Padres/Acudientes**: esquemas Pydantic (`backend/app/schemas/guardians.py`),
  servicio de lógica de negocio (`backend/app/services/guardians.py` con CRUD,
  soft delete, vinculación estudiante↔tutor vía `student_guardians`,
  creación de cuenta de usuario con enlace de activación),
  endpoints REST (`backend/app/api/v1/guardians.py`:
  `POST/GET/PUT/DELETE /guardians`, `GET /guardians/{id}`,
  `POST/GET /guardians/{id}/students`, `POST /guardians/{id}/user-account`)
  con protección RBAC.
- **FASE 7 — Grados/Cursos/Años académicos + Matrículas + documentos**:
  esquemas Pydantic (`backend/app/schemas/academic.py`, `backend/app/schemas/enrollments.py`),
  servicios de lógica de negocio (`backend/app/services/academic.py`,
  `backend/app/services/enrollments.py` con CRUD completo para años académicos,
  grados, cursos, períodos, tipos de documento, matrículas y documentos de
  matrícula),
  endpoints REST (`backend/app/api/v1/academic.py`, `backend/app/api/v1/enrollments.py`):
  `POST/GET/PUT/DELETE` para `/academic/years`, `/academic/grades`,
  `/academic/courses`, `/academic/periods`, `/enrollments/document-types`,
  `/enrollments`, `POST/GET /enrollments/{id}/documents`, todo con protección RBAC.
- **FASE 8 — Mensualidades/Pagos/Cartera + política de mora**:
  esquemas Pydantic (`backend/app/schemas/financial.py`),
  servicio financiero (`backend/app/services/financial.py` con CRUD de
  mensualidades, pagos, descuentos/recargos, y cálculo de cartera por estudiante
  con detección de morosos),
  endpoints REST (`backend/app/api/v1/financial.py`):
  `POST/GET/PUT/DELETE /charges`, `POST/GET/PUT/DELETE /charges/payments`,
  `POST/GET /charges/{id}/adjustments`, `GET /charges/cartera`, todo con protección RBAC.
- **FASE 9 — Boletines + Storage**:
  esquemas Pydantic (`backend/app/schemas/reports.py`),
  abstracción de storage (`backend/app/infrastructure/storage.py` con soporte
  para Oracle Object Storage / S3 compatible y fallback desarrollo),
  servicio de boletines (`backend/app/services/reports.py` con upload, listado,
  reemplazo de versiones, soft delete y URLs firmadas temporales),
  endpoints REST (`backend/app/api/v1/reports.py`:
  `POST/GET/PUT/DELETE /reports`, `GET /reports/{id}/download`) con protección RBAC.
- **FASE 10 — Dashboard**:
  esquemas Pydantic (`backend/app/schemas/dashboard.py`),
  servicio de dashboard (`backend/app/services/dashboard.py` con agregación de
  indicadores: estudiantes, matrículas, pagos, cartera, eventos, comunicaciones),
  endpoint REST (`backend/app/api/v1/dashboard.py`: `GET /dashboard`) con protección RBAC.
- **FASE 12 — Eventos + Mensajería + Galería**:
  esquemas Pydantic (`backend/app/schemas/phase12.py`),
  servicios (`backend/app/services/phase12.py` con EventService, MessagingService,
  GalleryService),
  endpoints REST (`backend/app/api/v1/events.py`, `backend/app/api/v1/messaging.py`,
  `backend/app/api/v1/gallery.py`):
  `POST/GET/PUT /events`, `POST/GET /conversations`, `GET/POST /conversations/{id}/messages`,
  `POST/GET /albums`, `POST/GET /albums/{id}/media`, todo con protección RBAC.
- **FASE 13 — Testing**:
  tests unitarios de seguridad (`backend/app/tests/test_security.py`),
  tests de integración de auth (`backend/app/tests/test_auth.py`),
  tests de integración de estudiantes (`backend/app/tests/test_students.py`),
  tests E2E esqueleto (`backend/app/tests/test_e2e.py`).
- **FASE 14 — Hardening de seguridad**:
  `SecurityMiddleware` en `backend/app/core/security_middleware.py` con headers
  de seguridad (CSP, X-Frame-Options, Referrer-Policy, HSTS), rate limiting en
  memoria por IP/endpoint y registro de auditoría de cada request.
  Versión del API actualizada a 0.2.0.
