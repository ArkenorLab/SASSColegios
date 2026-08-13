# Deployment — Happy Face

**Estado**: esqueleto. El procedimiento detallado paso a paso para Oracle
Cloud (firewall, HTTPS/Certbot, dominio, rollback) se construye en la Fase 16.
Este documento fija lo ya decidido para no repetirlo, y las variables reales
(host de Postgres, dominio) se completan cuando estén confirmadas.

## Variables de entorno

Ver `.env.example` para la lista completa. Nunca commitear `.env` real.
`SECRET_KEY` se genera con:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Base de datos en producción

El VPS ya tiene una instancia de PostgreSQL en uso por otra aplicación. Para
Happy Face:

1. Crear una base de datos y un rol **exclusivos** dentro de esa instancia
   (aislamiento; nunca compartir la base de datos con la otra app).
2. `DATABASE_URL` en el `.env` de producción apunta a esa instancia con esas
   credenciales dedicadas.
3. No se define un servicio `postgres` en `docker-compose.prod.yml` — solo en
   `docker-compose.dev.yml`, para desarrollo local aislado.

Si esa instancia corre en otro stack de Docker en el mismo host, conectar
ambos stacks vía una red Docker externa compartida es preferible a exponer el
puerto 5432 al host — esto se resuelve en la Fase 16 cuando se conozca la
configuración exacta del otro stack.

## Arquitectura de imágenes (multi-arch)

El shape real del VPS de Oracle Cloud Always Free (Ampere A1 ARM vs x86
Micro) todavía no está confirmado. Para no bloquear el desarrollo en esa
decisión, el pipeline de CI construye las imágenes Docker para
`linux/amd64` y `linux/arm64` (`docker buildx`, ver `.github/workflows/ci.yml`)
— el mismo build sirve para cualquiera de los dos shapes.

## Healthchecks (Fase 15)

Todos los servicios (`backend`, `frontend`, `redis`, `nginx`, y `postgres` en
desarrollo) tienen `HEALTHCHECK`/`healthcheck:` propios — `backend` arranca
solo después de que Redis (y Postgres, en desarrollo) reporten sanos, no
solo "iniciados". Verificar el estado real de cada contenedor:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

Esto es a nivel de contenedor Docker (local al host) — el monitoreo externo
(alertas si el sitio cae, dashboard de uptime) sigue siendo la Fase 17.

## Comandos

```bash
# Build + arranque en producción
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

# Ver logs
docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f backend

# Apagar
docker compose -f docker-compose.yml -f docker-compose.prod.yml down
```

## Pendiente para fases posteriores

- HTTPS con Let's Encrypt/Certbot + renovación automática (Fase 16).
- Estructura de dominio `www.dominio.com` / `app.dominio.com` (Fase 16, según
  nombre real del dominio).
- Backups automáticos de PostgreSQL y verificación de restauración (Fase 17).
- Monitoreo externo / alertas de caída (Fase 17) — distinto de los
  healthchecks de contenedor ya implementados en la Fase 15.
- Migraciones Alembic ejecutándose como parte del deploy (Fase 3 en adelante).
