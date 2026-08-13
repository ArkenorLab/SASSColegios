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
