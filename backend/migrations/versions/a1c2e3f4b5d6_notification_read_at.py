"""notification_read_at

Revision ID: a1c2e3f4b5d6
Revises: e7d96b7fe44e
Create Date: 2026-08-20 15:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a1c2e3f4b5d6'
down_revision: str | None = 'e7d96b7fe44e'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('notifications', sa.Column('read_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(
        op.f('ix_notifications_user_id_read_at'), 'notifications', ['user_id', 'read_at']
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_notifications_user_id_read_at'), table_name='notifications')
    op.drop_column('notifications', 'read_at')
