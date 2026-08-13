#!/usr/bin/env bash
# Backup de PostgreSQL — ver BACKUPS.md para la política de retención y el
# procedimiento de restauración/verificación completo.
#
# Uso:
#   DATABASE_URL=postgresql://user:pass@host:5432/happyface ./scripts/backup_db.sh [directorio_destino]
#
# No requiere pg_dump instalado en el host: usa la imagen postgres:16-alpine
# (la misma que ya usa docker-compose.dev.yml) como herramienta efímera, así
# funciona igual en el VPS que en cualquier máquina con Docker.
set -euo pipefail

: "${DATABASE_URL:?Falta DATABASE_URL (ej. postgresql://user:pass@host:5432/happyface)}"

DEST_DIR="${1:-./backups}"
mkdir -p "$DEST_DIR"

TIMESTAMP=$(date -u +%Y%m%d_%H%M%S)
FILENAME="happyface_${TIMESTAMP}.sql.gz"

# El proyecto usa el prefijo async (postgresql+asyncpg://) en DATABASE_URL;
# pg_dump necesita el prefijo estándar de libpq.
PG_URL="${DATABASE_URL/postgresql+asyncpg:\/\//postgresql://}"

docker run --rm -e PGCONNECT_TIMEOUT=10 postgres:16-alpine \
    pg_dump --no-owner --no-privileges --dbname "$PG_URL" | gzip > "$DEST_DIR/$FILENAME"

echo "Backup creado: $DEST_DIR/$FILENAME ($(du -h "$DEST_DIR/$FILENAME" | cut -f1))"

# Retención simple (mantiene los últimos N días en este directorio local).
# La política completa de 7 diarios/4 semanales/6 mensuales (sección 21 del
# requerimiento) se implementa mejor con lifecycle rules del bucket de
# Object Storage destino (Fase 16) que reintentando esa lógica en bash —
# ver BACKUPS.md, sección "Retención".
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
find "$DEST_DIR" -name 'happyface_*.sql.gz' -mtime +"$RETENTION_DAYS" -delete
