"""institution branding and slug

Revision ID: 55c91c4999ea
Revises: 07fc2fc03335
Create Date: 2026-08-14 20:08:01.125653

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "55c91c4999ea"
down_revision: str | None = "07fc2fc03335"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # `slug` empieza nullable a propósito: la institución existente
    # (Happy Face, sembrada antes de que este campo existiera) no tiene
    # valor todavía. Se rellena y recién después se vuelve NOT NULL, para
    # no romper el upgrade contra una base con datos reales.
    op.add_column("institutions", sa.Column("slug", sa.String(length=50), nullable=True))
    op.add_column("institutions", sa.Column("logo_url", sa.String(length=500), nullable=True))
    op.add_column("institutions", sa.Column("primary_color", sa.String(length=7), nullable=True))
    # Asume una sola institución preexistente (cierto hoy: Happy Face es
    # la única sembrada). Si esto corriera contra una base con más de una
    # fila sin slug, el UNIQUE de abajo fallaría — señal correcta de que
    # ese escenario nunca debería haber existido sin slug desde el vamos.
    op.execute("UPDATE institutions SET slug = 'happy-face' WHERE slug IS NULL")
    op.alter_column("institutions", "slug", nullable=False)
    op.create_unique_constraint(op.f("uq_institutions_slug"), "institutions", ["slug"])


def downgrade() -> None:
    op.drop_constraint(op.f("uq_institutions_slug"), "institutions", type_="unique")
    op.drop_column("institutions", "primary_color")
    op.drop_column("institutions", "logo_url")
    op.drop_column("institutions", "slug")
