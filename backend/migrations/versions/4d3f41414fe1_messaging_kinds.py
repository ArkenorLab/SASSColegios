"""messaging_kinds

Revision ID: 4d3f41414fe1
Revises: a1c2e3f4b5d6
Create Date: 2026-08-20 17:40:34.982910

Fase 41 — mensajería más allá de Director↔Padre (Docente↔Padre,
Director↔Docente, Docente↔Estudiante). Reemplaza el único índice único
global de `conversation_participants.user_id` (Fase 27, asumía que un
usuario tenía como máximo una conversación en todo el sistema) por dos
índices únicos parciales por `kind` — ver el docstring del modelo
`ConversationParticipant` para el porqué de cada uno.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = '4d3f41414fe1'
down_revision: str | None = 'a1c2e3f4b5d6'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # server_default en ambos `kind`: backfillea las filas existentes (todas
    # Director-Padre hasta esta fase) sin necesitar un UPDATE aparte.
    op.add_column(
        'conversation_participants',
        sa.Column(
            'kind',
            sa.Enum('DIRECTOR_PADRE', 'DIRECTOR_DOCENTE', 'DOCENTE_PADRE', 'DOCENTE_ESTUDIANTE', name='conversationkind', native_enum=False, create_constraint=True, length=32),
            nullable=False,
            server_default='DIRECTOR_PADRE',
        ),
    )
    op.add_column('conversation_participants', sa.Column('counterpart_user_id', sa.Integer(), nullable=True))
    op.drop_constraint('uq_conversation_participants_user_id', 'conversation_participants', type_='unique')
    op.create_index('uq_conv_participants_pair_kind_user_counterpart', 'conversation_participants', ['kind', 'user_id', 'counterpart_user_id'], unique=True, postgresql_where=sa.text('counterpart_user_id IS NOT NULL'))
    op.create_index('uq_conv_participants_role_kind_user', 'conversation_participants', ['kind', 'user_id'], unique=True, postgresql_where=sa.text('counterpart_user_id IS NULL'))
    op.create_foreign_key(op.f('fk_conversation_participants_counterpart_user_id_users'), 'conversation_participants', 'users', ['counterpart_user_id'], ['id'])
    op.add_column(
        'conversations',
        sa.Column(
            'kind',
            sa.Enum('DIRECTOR_PADRE', 'DIRECTOR_DOCENTE', 'DOCENTE_PADRE', 'DOCENTE_ESTUDIANTE', name='conversationkind', native_enum=False, create_constraint=True, length=32),
            nullable=False,
            server_default='DIRECTOR_PADRE',
        ),
    )


def downgrade() -> None:
    op.drop_column('conversations', 'kind')
    op.drop_constraint(op.f('fk_conversation_participants_counterpart_user_id_users'), 'conversation_participants', type_='foreignkey')
    op.drop_index('uq_conv_participants_role_kind_user', table_name='conversation_participants', postgresql_where=sa.text('counterpart_user_id IS NULL'))
    op.drop_index('uq_conv_participants_pair_kind_user_counterpart', table_name='conversation_participants', postgresql_where=sa.text('counterpart_user_id IS NOT NULL'))
    op.create_unique_constraint('uq_conversation_participants_user_id', 'conversation_participants', ['user_id'])
    op.drop_column('conversation_participants', 'counterpart_user_id')
    op.drop_column('conversation_participants', 'kind')
