"""institution logo storage key

Revision ID: d4f6a1c9e2b7
Revises: 4ad0fdb92a48
Create Date: 2026-08-18 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4f6a1c9e2b7"
down_revision: str | None = "4ad0fdb92a48"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "institutions", sa.Column("logo_storage_key", sa.String(length=300), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("institutions", "logo_storage_key")
