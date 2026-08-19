"""merge fase-26/29 and fase-28 migration heads

Revision ID: 3bb3e134ac02
Revises: a853e2b178a6, d4f6a1c9e2b7
Create Date: 2026-08-19 20:22:35.471114

Punto de merge sin cambios de esquema (`alembic merge heads`) — las
Fases 26/29 (accent_color/logo_storage_key en `institutions`) y la
Fase 28 (UNIQUE en `conversation_participants.user_id`) se ramificaron
ambas de `cb2716510824` en ramas hermanas y llegaron a `develop` con dos
heads reales. No hace falta reconciliar datos: son columnas/tablas
distintas, sin relación entre sí.
"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "3bb3e134ac02"
down_revision: str | None = ("a853e2b178a6", "d4f6a1c9e2b7")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
