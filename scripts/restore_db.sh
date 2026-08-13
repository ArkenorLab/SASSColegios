#!/usr/bin/env bash
# Restaura un backup generado por backup_db.sh — pensado para la prueba de
# restauración obligatoria de BACKUPS.md, NUNCA para correr contra la base
# de producción sin pensarlo dos veces (sobreescribe todo lo que haya en el
# destino).
#
# Uso:
#   DATABASE_URL=postgresql://user:pass@host:5432/happyface_restore_test \
#     ./scripts/restore_db.sh backups/happyface_20260813_120000.sql.gz
set -euo pipefail

: "${DATABASE_URL:?Falta DATABASE_URL (la base DESTINO — nunca la de producción real)}"

DUMP_FILE="${1:?Falta la ruta del archivo .sql.gz a restaurar}"
if [ ! -f "$DUMP_FILE" ]; then
    echo "No existe: $DUMP_FILE" >&2
    exit 1
fi

PG_URL="${DATABASE_URL/postgresql+asyncpg:\/\//postgresql://}"

echo "Restaurando $DUMP_FILE en $PG_URL ..."
gunzip -c "$DUMP_FILE" | docker run --rm -i -e PGCONNECT_TIMEOUT=10 postgres:16-alpine \
    psql --quiet "$PG_URL"

echo "Restauración completa. Verificar manualmente (ver BACKUPS.md, sección \"Prueba de restauración\")."
