# Monitoring — Happy Face

**Estado**: lo que corre dentro de Docker y no depende de tener el VPS real
ya está implementado y probado (healthchecks, logs estructurados con
rotación). Lo que depende de la cuenta de Oracle Cloud o de un dominio real
(alarmas nativas, un monitor externo de uptime) queda documentado como
procedimiento a seguir, no ejecutado — ver "Pendiente, sin poder probarse"
al final.

## Qué ya existe (dentro de Docker, verificado)

### Healthchecks de contenedor (Fase 15)

Los cinco servicios (`backend`, `frontend`, `redis`, `nginx`, y `postgres`
en desarrollo) tienen `HEALTHCHECK`/`healthcheck:` reales — ver
`DEPLOYMENT.md`, sección "Healthchecks". `backend` no arranca hasta que
Redis (y Postgres, en desarrollo) reporten sanos. Verificar:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

Esto detecta un contenedor caído/colgado a nivel de Docker en el propio
host — no reemplaza un monitor externo (si el host entero cae, esto no lo
sabe nadie afuera, ver más abajo).

### Endpoints de liveness/readiness

- `GET /health` — el proceso backend está vivo, no toca dependencias.
- `GET /ready` — valida que Postgres y Redis respondan (`SELECT 1` /
  `PING`). Es lo que consume el `healthcheck:` de `nginx` y lo que
  consumiría un monitor externo real.

### Logs estructurados con rotación (Fase 16/17)

`app.core.logging.JsonFormatter` — cada línea de log es un objeto JSON
(`timestamp`/`level`/`logger`/`message`), fácil de parsear con cualquier
herramienta de log aggregation futura sin cambiar el formato. La rotación
(`docker-compose.yml`, `x-logging`: driver `json-file`, `max-size: 10m`,
`max-file: 3` por servicio) evita que los logs llenen el disco de una VPS
Always Free en una sesión larga — antes de esto no existía ningún límite.

## Qué falta, sin poder probarse todavía

### Oracle Cloud Monitoring/Alarms nativo

Gratuito dentro del tier Always Free — alarmas de CPU/RAM/disco de la
instancia. Requiere la cuenta de Oracle Cloud real y su consola; no hay
nada que preparar de antemano en este repo, es configuración pura del
proveedor. Documentar aquí la alarma exacta configurada una vez exista.

### Monitor externo de uptime (recomendado: Uptime Kuma)

Uptime Kuma es liviano, corre en un contenedor Docker propio (imagen
`louislam/uptime-kuma`, compatible ARM64 — relevante si el VPS termina
siendo Ampere A1), y no depende de que el sitio mismo esté sano para
avisar que cayó (lo cual sí sería un problema si viviera en el mismo
stack/host sin redundancia — para monitoreo externo real, lo ideal es que
corra en otra máquina, aunque para el presupuesto de este proyecto un
contenedor separado en el mismo VPS ya es mejor que nada). Pendiente de
decidir dónde vive exactamente hasta confirmar el VPS real.

Configuración objetivo una vez exista:
- Monitor HTTP(S) contra `https://TU_DOMINIO/health` cada 1-5 min.
- Notificación (email, o un canal ya existente del equipo) si falla N
  veces consecutivas.

### Qué NO se construye (decisión de FASE 0, sigue vigente)

Un stack de observabilidad completo (Prometheus + Grafana, tracing
distribuido, etc.) es sobreingeniería para una sola institución en una VPS
Always Free — se reevaluaría solo si el shape real de la VPS confirmado
(Ampere A1 vs x86 Micro, ver DEPLOYMENT.md) da margen de sobra, y solo si
en la práctica los healthchecks + un monitor de uptime externo resultan
insuficientes.
