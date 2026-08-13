# Deployment — Happy Face

**Estado**: sin acceso real a una VPS de Oracle Cloud ni a un dominio
confirmado, así que este documento es un runbook preparado de antemano, no
una bitácora de un despliegue ya hecho. Todo lo que se puede construir y
probar sin esas dos cosas (healthchecks, la plantilla de NGINX con HTTPS, el
servicio de Certbot, los procedimientos exactos) ya está listo; lo que
depende de tenerlas (el primer `certbot certonly` real, el firewall del
VPS, el DNS) queda como instrucciones paso a paso a ejecutar cuando existan.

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

## HTTPS con Let's Encrypt (Fase 16)

Certbot y NGINX tienen un problema de huevo-y-gallina en Docker: NGINX no
arranca si `ssl_certificate` apunta a un archivo que todavía no existe, y
ese archivo solo existe después de que Certbot emita el certificado — pero
Certbot necesita que algo esté escuchando en el puerto 80 del dominio real
para validarlo. La secuencia correcta, en orden:

1. **DNS primero**: el dominio real (`A`/`AAAA`) debe apuntar ya a la IP
   del VPS antes de pedir el certificado — Let's Encrypt valida contra el
   dominio en vivo, no contra `localhost`.
2. **Arrancar con el NGINX actual (sin HTTPS)**: `infra/nginx/nginx.conf`
   ya sirve `/.well-known/acme-challenge/` sobre HTTP puro — es lo que
   Certbot necesita para la validación, y no requiere ningún certificado
   para funcionar.
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d nginx backend frontend redis
   ```
3. **Pedir el certificado inicial** (comando manual, una sola vez —
   `docker-compose.prod.yml` solo define la *renovación* automática, no la
   emisión inicial):
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm certbot \
     certbot certonly --webroot -w /var/www/certbot -d TU_DOMINIO --email TU_EMAIL --agree-tos --no-eff-email
   ```
4. **Activar HTTPS**: copiar `infra/nginx/nginx.prod-ssl.conf.example` sobre
   `infra/nginx/nginx.conf`, reemplazar `TU_DOMINIO` por el dominio real, y:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
   ```
5. **Renovación**: ya queda automática — el servicio `certbot` de
   `docker-compose.prod.yml` corre `certbot renew` cada 12h (Certbot decide
   solo si hace falta renovar según cuánto le quede al certificado vigente).
   NGINX necesita un `nginx -s reload` después de una renovación real para
   servir el certificado nuevo — no se automatiza todavía; verificar
   manualmente hasta que se confirme el dominio real y se pueda probar.

### Estructura de dominio

Recomendación (sección 39 del requerimiento original): `www.TU_DOMINIO`
para la landing pública, `app.TU_DOMINIO` para login/portal/admin, ambos
detrás del mismo NGINX. Pendiente de decisión real hasta tener el dominio
comprado — hoy `nginx.conf` usa `server_name _` (cualquier host), suficiente
mientras no haya un dominio que distinguir.

## Backups y monitoreo (Fase 17)

Ver `BACKUPS.md` y `MONITORING.md` — documentos separados porque, a
diferencia de HTTPS, no dependen de tener el dominio confirmado, solo de
tener la instancia de Postgres del VPS y las credenciales de Oracle Cloud.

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

## Lo que sigue sin poder probarse de verdad

Todo lo de arriba (la plantilla de NGINX, el servicio `certbot`, los
comandos exactos) está escrito y su sintaxis validada donde se pudo (ver
CHANGELOG.md), pero nada de esto se ejecutó contra un dominio ni una VPS
real — eso requiere:

- Confirmar el dominio real y que su DNS ya apunte al VPS.
- Acceso real a la instancia de Oracle Cloud (firewall, IP pública).
- Correr el paso 3 de "HTTPS con Let's Encrypt" de verdad (Let's Encrypt no
  emite certificados contra dominios que no resuelven).
- Probar una restauración real de un backup (ver BACKUPS.md) — un backup
  nunca verificado no es un backup, es una promesa.
