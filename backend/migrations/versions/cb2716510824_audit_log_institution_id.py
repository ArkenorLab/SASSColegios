"""audit log institution id

Revision ID: cb2716510824
Revises: 589e0e6397db
Create Date: 2026-08-14 21:06:51.345989

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "cb2716510824"
down_revision: str | None = "589e0e6397db"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("audit_logs", sa.Column("institution_id", sa.Integer(), nullable=True))
    op.create_index(
        op.f("ix_audit_logs_institution_id"), "audit_logs", ["institution_id"], unique=False
    )
    op.create_foreign_key(
        op.f("fk_audit_logs_institution_id_institutions"),
        "audit_logs",
        "institutions",
        ["institution_id"],
        ["id"],
    )

    conn = op.get_bind()
    # Paso 1: filas con actor real heredan la institución de ese usuario.
    conn.execute(
        sa.text(
            "UPDATE audit_logs SET institution_id = users.institution_id "
            "FROM users WHERE audit_logs.user_id = users.id"
        )
    )
    # Paso 2: altas de institución (user_id NULL) — resource_id YA ES el
    # institution_id de la institución recién creada.
    conn.execute(
        sa.text(
            "UPDATE audit_logs SET institution_id = resource_id "
            "WHERE resource_type = 'institution' AND institution_id IS NULL"
        )
    )
    # El resto (ej. login fallido con un correo que no existe en ningún
    # tenant) se queda con institution_id NULL a propósito — no hay
    # institución real que asignarle (ver modelo AuditLog).


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_audit_logs_institution_id_institutions"), "audit_logs", type_="foreignkey"
    )
    op.drop_index(op.f("ix_audit_logs_institution_id"), table_name="audit_logs")
    op.drop_column("audit_logs", "institution_id")
