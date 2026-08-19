from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Institution, Role, User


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
