"""conversation_participants unique user_id

Revision ID: a853e2b178a6
Revises: cb2716510824
Create Date: 2026-08-18 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a853e2b178a6"
down_revision: str | None = "cb2716510824"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    # Bug real (Fase 28, encontrado con un test E2E de Playwright, no un
    # test de backend): dos requests casi simultáneos a "iniciar
    # conversación" (el doble-montaje de efectos de React StrictMode en
    # dev, pero también posible en producción con dos pestañas) podían ver
    # ambos "todavía no existe" antes de que ninguno confirmara su INSERT,
    # y terminaban creando dos `Conversation` para el mismo padre. Antes de
    # agregar el UNIQUE de abajo, limpia cualquier duplicado que ya exista:
    # por cada `user_id`, conserva la conversación con más mensajes (la que
    # el acudiente realmente usó; empate se rompe por el id más bajo) y
    # descarta las demás junto con sus mensajes -- sin su único
    # participante quedarían inalcanzables para siempre desde la app de
    # todos modos.
    conn.execute(
        sa.text(
            """
            CREATE TEMPORARY TABLE conversation_winners AS
            SELECT DISTINCT ON (cp.user_id)
                cp.user_id,
                cp.conversation_id AS keep_conversation_id
            FROM conversation_participants cp
            ORDER BY
                cp.user_id,
                (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = cp.conversation_id) DESC,
                cp.conversation_id ASC
            """
        )
    )
    conn.execute(
        sa.text(
            """
            DELETE FROM messages
            WHERE conversation_id IN (
                SELECT cp.conversation_id
                FROM conversation_participants cp
                JOIN conversation_winners w ON w.user_id = cp.user_id
                WHERE cp.conversation_id != w.keep_conversation_id
            )
            """
        )
    )
    conn.execute(
        sa.text(
            """
            DELETE FROM conversation_participants cp
            USING conversation_winners w
            WHERE cp.user_id = w.user_id AND cp.conversation_id != w.keep_conversation_id
            """
        )
    )
    conn.execute(
        sa.text(
            """
            DELETE FROM conversations c
            WHERE NOT EXISTS (
                SELECT 1 FROM conversation_participants cp WHERE cp.conversation_id = c.id
            )
            """
        )
    )
    conn.execute(sa.text("DROP TABLE conversation_winners"))

    op.create_unique_constraint(
        op.f("uq_conversation_participants_user_id"),
        "conversation_participants",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("uq_conversation_participants_user_id"),
        "conversation_participants",
        type_="unique",
    )
