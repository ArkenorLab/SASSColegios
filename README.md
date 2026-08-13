# Happy Face

Plataforma de gestión para guardería/colegio (matrículas, padres/acudientes,
pagos, boletines, mensajería, eventos). Ver el análisis completo de FASE 0 en
`requerimientos.md` (prompt maestro original) y `ARCHITECTURE.md` (arquitectura
aprobada).

Estado actual: **Fase 2 — inicialización del proyecto**. Solo existe el
esqueleto (estructura de carpetas, health checks, Docker, CI). Los módulos de
negocio (estudiantes, matrículas, pagos, boletines...) llegan en las fases
siguientes del roadmap (ver `ARCHITECTURE.md`).

## Estructura del repositorio

```text
backend/    FastAPI — monolito modular (api/services/repositories/domain/...)
frontend/   Next.js + TypeScript + Tailwind (landing + portal + admin)
infra/      Configuración de NGINX (reverse proxy, TLS en producción)
.github/    Workflows de CI
```

## Requisitos

- Docker + Docker Compose v2 (`docker compose`, no el binario legacy `docker-compose`)
- Para desarrollo sin Docker del frontend/backend: Node.js 22+ y Python 3.12+

## Desarrollo local

```bash
cp .env.example .env
# Editar .env: como mínimo generar SECRET_KEY
#   python -c "import secrets; print(secrets.token_urlsafe(64))"

docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

- Frontend: http://localhost:3001
- Backend: http://localhost:8001 (`/health`, `/ready`)
- Vía NGINX: http://localhost:8080 (proxya `/api/` al backend y el resto al frontend)
- Postgres (solo dev, en contenedor): `localhost:5433`

Estos son los puertos de host por defecto (`DEV_*_PORT` en `.env.example`),
elegidos para no chocar con los puertos "de siempre" (3000/8000/80/5432) que
suelen estar ocupados por otros proyectos en una máquina compartida. Los
puertos internos de los contenedores no cambian; ajustar `DEV_*_PORT` en
`.env` si estos tampoco están libres.

## Producción

Ver `DEPLOYMENT.md`. Resumen: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`,
sin Postgres en contenedor (se usa la instancia ya existente en el VPS), con
NGINX manejando HTTPS/Let's Encrypt.

## Calidad

```bash
# Backend
cd backend && pip install -r requirements-dev.txt
ruff check . && black --check . && mypy app && pytest

# Frontend
cd frontend && npm install
npm run lint && npm run type-check && npm run build
```

## Documentación

- [ARCHITECTURE.md](ARCHITECTURE.md) — arquitectura, stack, roadmap
- [DATABASE.md](DATABASE.md) — modelo de datos (se completa en Fase 3)
- [API.md](API.md) — endpoints (se completa por fase, a medida que se implementan)
- [SECURITY.md](SECURITY.md) — modelo de amenazas y privacidad de datos de menores
- [DEPLOYMENT.md](DEPLOYMENT.md) — despliegue en Oracle Cloud
- [CONTRIBUTING.md](CONTRIBUTING.md) — GitFlow y Conventional Commits
- [CHANGELOG.md](CHANGELOG.md)
