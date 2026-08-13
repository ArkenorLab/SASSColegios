# Backups — Happy Face

**Estado**: el mecanismo de backup/restauración de PostgreSQL está
implementado y **probado de verdad** contra una base real (ver "Prueba de
restauración realizada" más abajo) — no es solo un plan. Lo que falta es
específico a no tener credenciales reales de Oracle Cloud: la subida
automática a Object Storage y la ejecución en el VPS real vía cron.

## Qué se respalda y qué no

| Dato | Mecanismo | Frecuencia |
|---|---|---|
| Base de datos PostgreSQL | `pg_dump` completo (`scripts/backup_db.sh`) | Diario (cron, ver abajo) |
| Archivos (boletines, fotos de galería) | Ninguno todavía en desarrollo (volumen local); en producción real, el versionado/lifecycle del bucket de Object Storage (Fase 16) hace las veces de backup — un bucket versionado no pierde un archivo sobreescrito o borrado por error | N/A hasta la Fase 16 |
| Sesiones (Redis) | **Ninguno, a propósito** — son efímeras por diseño; perderlas en un incidente solo obliga a los usuarios activos a loguearse de nuevo, no es una pérdida de datos real | — |
| Configuración (`.env`, compose) | Versionado en Git como `.env.example` (sin secretos reales) — los secretos reales viven fuera del repo, ver SECURITY.md | — |

## `scripts/backup_db.sh`

No requiere `pg_dump` instalado en el host: usa la imagen `postgres:16-alpine`
como herramienta efímera (`docker run --rm ...`), así que funciona igual en
cualquier máquina con Docker, sin instalar nada adicional en el VPS.

```bash
DATABASE_URL=postgresql://usuario:password@host:5432/happyface ./scripts/backup_db.sh /ruta/a/backups
```

Produce `happyface_YYYYMMDD_HHMMSS.sql.gz` en el directorio destino, y borra
localmente los dumps con más de `BACKUP_RETENTION_DAYS` días (14 por
defecto) — una retención simple mientras no hay Object Storage; ver
"Retención" más abajo para la política completa.

### Programar el backup diario (cron, en el VPS real)

```cron
0 3 * * * DATABASE_URL="postgresql://..." /ruta/al/repo/scripts/backup_db.sh /ruta/a/backups >> /var/log/happyface-backup.log 2>&1
```

## `scripts/restore_db.sh`

```bash
DATABASE_URL=postgresql://usuario:password@host:5432/BASE_DESTINO ./scripts/restore_db.sh backups/happyface_20260813_120000.sql.gz
```

**Nunca** apuntar `DATABASE_URL` a la base de producción real salvo que sea
efectivamente una recuperación de desastre intencional — restaura
sobreescribiendo todo lo que exista en el destino. Para la prueba periódica
de restauración (ver abajo), siempre contra una base nueva/descartable.

## Retención

Política objetivo (sección 21 del requerimiento original): **7 diarios / 4
semanales / 6 mensuales**. `scripts/backup_db.sh` hoy solo implementa una
retención simple ("conservar los últimos N días") porque una rotación
completa tipo abuelo-padre-hijo es más simple y más robusta como reglas de
lifecycle del propio bucket de Object Storage (Fase 16) que reimplementada
a mano en bash — cuando ese bucket exista, la subida se agrega a
`backup_db.sh` (ej. `rclone`/`aws s3 cp` contra el endpoint S3-compatible de
Oracle) y la retención completa se configura ahí, no aquí.

## Prueba de restauración realizada

Un backup nunca verificado no es un backup, es una promesa (principio de
FASE 0). Se probó el ciclo completo contra un Postgres real de desarrollo:

1. `backup_db.sh` contra una base con datos reales de la app → produjo un
   `.sql.gz` de 12KB.
2. Se creó una base nueva, vacía, sin relación con el backup.
3. `restore_db.sh` restauró el dump completo en la base nueva sin errores.
4. Se verificó que los datos restaurados coinciden con el origen (`SELECT
   count(*) FROM users` y el email del usuario director, exactos).

Esto prueba que el *mecanismo* funciona. Lo que sigue pendiente, y no se
puede probar sin acceso real:

- Correr esto contra la instancia de Postgres real del VPS (hoy solo se
  probó contra Postgres de desarrollo).
- La subida automática del backup a Object Storage.
- Una prueba de restauración con el volumen de datos real de producción
  (tiempo que toma, tamaño del dump) — recomendado repetirla cuando la
  base de producción tenga un tamaño representativo, no solo una vez al
  lanzar.
