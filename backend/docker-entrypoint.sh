#!/bin/sh
set -e

# Las migraciones son parte del arranque, nunca un paso manual sobre
# producción (ver DEPLOYMENT.md / sección 53 del requerimiento). Correr
# "alembic upgrade head" antes de servir tráfico es seguro de repetir: si ya
# están aplicadas, no hace nada.
alembic upgrade head

exec "$@"
