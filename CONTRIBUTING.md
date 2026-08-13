# Contribuir — Happy Face

## GitFlow

```text
main       producción, protegida — solo vía release/hotfix con aprobación
develop    integración — base de las ramas feature
feature/*  una funcionalidad, se mergea a develop vía PR
release/*  estabilización antes de pasar a main
hotfix/*   arreglos urgentes directo desde main
```

Nunca trabajar directamente sobre `main`. Ningún push, merge o borrado de
rama se hace de forma automática — siempre requiere aprobación explícita.

## Conventional Commits

```text
feat:     nueva funcionalidad
fix:      corrección de un bug
refactor: cambio de estructura sin cambiar comportamiento
test:     tests
docs:     documentación
chore:    tareas de mantenimiento (deps, configuración)
security: cambios de seguridad
perf:     mejoras de rendimiento
```

Ejemplo:

```text
feat(students): implementar registro de estudiantes
```

## Antes de un PR

```bash
# Backend
cd backend && ruff check . && black --check . && mypy app && pytest

# Frontend
cd frontend && npm run lint && npm run type-check && npm run build
```

### Base de datos de test (aislada de la de desarrollo)

Desde la Fase 13, cada test corre dentro de su propia transacción con
SAVEPOINT que se revierte al terminar (`tests/conftest.py`) — ningún test
deja datos residuales para el siguiente, ni siquiera si la app hace
`commit()` internamente. Esto **no reemplaza** tener una base ya migrada y
sembrada; solo aísla lo que cada test crea encima de eso.

En CI esto ya funciona solo (Postgres efímero, limpio en cada corrida). En
local, para no ensuciar la base de desarrollo (`happyface`, con el seed de
`director@happyface.internal` y los datos que uses a mano), corre los tests
contra una base dedicada:

```bash
# Una sola vez: crear, migrar y sembrar la base de test
docker exec rag-postgres-1 psql -U happyface -d postgres -c "CREATE DATABASE happyface_test;"
docker exec -e DATABASE_URL="postgresql+asyncpg://happyface:changeme@postgres:5432/happyface_test" \
  rag-backend-1 sh -c "alembic upgrade head && python -m scripts.seed"

# Cada vez que corras los tests
docker exec -e DATABASE_URL="postgresql+asyncpg://happyface:changeme@postgres:5432/happyface_test" \
  rag-backend-1 pytest
```

Ajusta usuario/contraseña si tu `.env` local los cambió.

## Forma de trabajo por funcionalidad

1. Analizar el requisito y detectar ambigüedades antes de codificar.
2. Diseñar (esquema de datos, endpoints, permisos afectados).
3. Implementar.
4. Testear (unit + integration; E2E si el flujo es crítico).
5. Revisar seguridad: ¿cómo podría abusar de esto un usuario malicioso?
6. Ejecutar lint y tests localmente antes de abrir el PR.
7. Proponer el commit/PR y esperar aprobación antes de mergear a `develop`.
