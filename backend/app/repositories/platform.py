from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog, Institution, Role, User


async def list_all_institutions(db: AsyncSession) -> list[Institution]:
    """Sin filtro por institución a propósito: es la única consulta

    legítimamente cross-tenant del sistema, exclusiva del rol SUPERADMIN
    (ver `app.services.platform` y su permiso `platform:manage`).
    """
    stmt = select(Institution).order_by(Institution.name)
    return list((await db.execute(stmt)).scalars().all())


async def list_all_directors(db: AsyncSession) -> list[User]:
    """Todos los Directores de todas las instituciones, en una sola

    consulta (evita N+1 al armar el listado de instituciones con sus
    Directores) — igual de cross-tenant que `list_all_institutions`, con
    la misma justificación.
    """
    stmt = (
        select(User)
        .join(Role, Role.id == User.role_id)
        .where(Role.name == "DIRECTOR")
        .order_by(User.email)
    )
    return list((await db.execute(stmt)).scalars().all())


async def search_all_audit_logs(
    db: AsyncSession,
    *,
    action: str | None,
    resource_type: str | None,
    page: int,
    page_size: int,
) -> tuple[list[tuple[AuditLog, str | None, str | None]], int]:
    """Igual que `app.repositories.audit.search`, pero sin el filtro por

    `institution_id` — tan cross-tenant como `list_all_institutions`, con
    la misma justificación: exclusiva de `platform:manage`. Devuelve
    también el nombre de la institución (la fila no siempre queda clara
    de otra forma, ya que acá se mezclan varias).
    """
    base = (
        select(AuditLog, User.email, Institution.name)
        .outerjoin(User, User.id == AuditLog.user_id)
        .outerjoin(Institution, Institution.id == AuditLog.institution_id)
    )
    if action is not None:
        base = base.where(AuditLog.action == action)
    if resource_type is not None:
        base = base.where(AuditLog.resource_type == resource_type)

    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = (
        base.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1], row[2]) for row in rows], total
