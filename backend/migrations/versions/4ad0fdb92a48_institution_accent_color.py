"""institution accent color

Revision ID: 4ad0fdb92a48
Revises: cb2716510824
Create Date: 2026-08-14 23:12:48.761997

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4ad0fdb92a48"
down_revision: str | None = "cb2716510824"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("institutions", sa.Column("accent_color", sa.String(length=7), nullable=True))


def downgrade() -> None:
    op.drop_column("institutions", "accent_color")
