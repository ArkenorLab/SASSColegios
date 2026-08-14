"""roles per institution

Revision ID: 589e0e6397db
Revises: 55c91c4999ea
Create Date: 2026-08-14 20:54:21.789287

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "589e0e6397db"
down_revision: str | None = "55c91c4999ea"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # `institution_id` empieza nullable a propósito: los 4 roles
    # existentes (sembrados cuando Role todavía era global) no tienen
    # valor todavía. Se rellena y recién después se vuelve NOT NULL.
    op.add_column("roles", sa.Column("institution_id", sa.Integer(), nullable=True))
    # Se saca ANTES de clonar filas por nombre para otras instituciones —
    # si no, la segunda institución con un rol "DIRECTOR" choca contra
    # este mismo constraint (todavía sobre `name` a secas en este punto).
    op.drop_constraint("uq_roles_name", "roles", type_="unique")

    conn = op.get_bind()

    # La primera institución (menor id — hoy Happy Face) se queda dueña
    # de los 4 roles que ya existían: son, literalmente, los suyos desde
    # que se sembraron por primera vez.
    first_institution_id = conn.execute(
        sa.text("SELECT id FROM institutions ORDER BY id LIMIT 1")
    ).scalar()
    if first_institution_id is not None:
        conn.execute(
            sa.text("UPDATE roles SET institution_id = :inst WHERE institution_id IS NULL"),
            {"inst": first_institution_id},
        )

        # Cualquier otra institución preexistente (ej. instituciones de
        # prueba creadas antes de este fix, mientras Role todavía era
        # global) no tiene su propio catálogo de roles todavía — se
        # clona desde el de la primera institución, y los `users.role_id`
        # de esa institución (que hoy apuntan, por el mismo bug que esta
        # migración corrige, a los roles de la primera institución) se
        # reapuntan al equivalente clonado. No se toca `audit_logs`
        # (inmutable, ver SECURITY.md).
        other_institution_ids = [
            row[0]
            for row in conn.execute(
                sa.text("SELECT id FROM institutions WHERE id != :first"),
                {"first": first_institution_id},
            ).fetchall()
        ]
        source_roles = conn.execute(
            sa.text("SELECT id, name, description FROM roles WHERE institution_id = :inst"),
            {"inst": first_institution_id},
        ).fetchall()
        for other_id in other_institution_ids:
            for old_role_id, name, description in source_roles:
                new_role_id = conn.execute(
                    sa.text(
                        "INSERT INTO roles (institution_id, name, description) "
                        "VALUES (:inst, :name, :description) RETURNING id"
                    ),
                    {"inst": other_id, "name": name, "description": description},
                ).scalar()
                conn.execute(
                    sa.text(
                        "INSERT INTO role_permissions (role_id, permission_id) "
                        "SELECT :new_role, permission_id FROM role_permissions "
                        "WHERE role_id = :old_role"
                    ),
                    {"new_role": new_role_id, "old_role": old_role_id},
                )
                conn.execute(
                    sa.text(
                        "UPDATE users SET role_id = :new_role "
                        "WHERE institution_id = :inst AND role_id = :old_role"
                    ),
                    {"new_role": new_role_id, "inst": other_id, "old_role": old_role_id},
                )

    op.alter_column("roles", "institution_id", nullable=False)
    op.create_unique_constraint(
        op.f("uq_roles_institution_id_name"), "roles", ["institution_id", "name"]
    )
    op.create_foreign_key(
        op.f("fk_roles_institution_id_institutions"),
        "roles",
        "institutions",
        ["institution_id"],
        ["id"],
    )


def downgrade() -> None:
    conn = op.get_bind()
    op.drop_constraint(op.f("fk_roles_institution_id_institutions"), "roles", type_="foreignkey")
    op.drop_constraint(op.f("uq_roles_institution_id_name"), "roles", type_="unique")

    # Inverso del clonado del upgrade: cualquier institución que no sea
    # la primera pierde su catálogo propio (vuelve a depender del rol
    # global de la primera institución, reapuntando sus `users.role_id`
    # por nombre) — es la única forma de volver a un solo rol por nombre
    # en todo el sistema sin duplicados. Cambios de permisos hechos por
    # institución después del upgrade no sobreviven a este downgrade, lo
    # cual es esperable: es exactamente el cambio de semántica que este
    # downgrade revierte.
    first_institution_id = conn.execute(
        sa.text("SELECT id FROM institutions ORDER BY id LIMIT 1")
    ).scalar()
    if first_institution_id is not None:
        first_role_id_by_name = {
            name: role_id
            for role_id, name in conn.execute(
                sa.text("SELECT id, name FROM roles WHERE institution_id = :inst"),
                {"inst": first_institution_id},
            ).fetchall()
        }
        other_roles = conn.execute(
            sa.text("SELECT id, name, institution_id FROM roles WHERE institution_id != :inst"),
            {"inst": first_institution_id},
        ).fetchall()
        for role_id, name, inst_id in other_roles:
            target_role_id = first_role_id_by_name.get(name)
            if target_role_id is not None:
                conn.execute(
                    sa.text(
                        "UPDATE users SET role_id = :target "
                        "WHERE institution_id = :inst AND role_id = :old"
                    ),
                    {"target": target_role_id, "inst": inst_id, "old": role_id},
                )
            conn.execute(
                sa.text("DELETE FROM role_permissions WHERE role_id = :rid"), {"rid": role_id}
            )
            conn.execute(sa.text("DELETE FROM roles WHERE id = :rid"), {"rid": role_id})

    op.create_unique_constraint("uq_roles_name", "roles", ["name"])
    op.drop_column("roles", "institution_id")
