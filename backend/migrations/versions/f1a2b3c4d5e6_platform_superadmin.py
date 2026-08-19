"""platform superadmin: institution status, nullable institution_id

Revision ID: f1a2b3c4d5e6
Revises: 3bb3e134ac02
Create Date: 2026-08-19 00:00:00.000000

Fase 33 — Super Admin de plataforma: una cuenta sin institución que
gestiona todas las instituciones (suspender/activar, ver Directores).
`institutions.status` es la pieza de datos nueva; `users.institution_id`
y `roles.institution_id` pasan a ser opcionales para que exista un solo
rol (SUPERADMIN) y un solo tipo de cuenta sin institución — nunca una
cuenta de institución (Director/Docente/Padre/Estudiante) sin asignar,
eso sigue siendo un bug si llegara a pasar.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "3bb3e134ac02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "institutions",
        sa.Column(
            "status",
            sa.Enum(
                "ACTIVA",
                "SUSPENDIDA",
                name="institutionstatus",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
            server_default="ACTIVA",
        ),
    )
    op.alter_column("users", "institution_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column("roles", "institution_id", existing_type=sa.Integer(), nullable=True)


def downgrade() -> None:
    op.alter_column("roles", "institution_id", existing_type=sa.Integer(), nullable=False)
    op.alter_column("users", "institution_id", existing_type=sa.Integer(), nullable=False)
    op.drop_column("institutions", "status")
