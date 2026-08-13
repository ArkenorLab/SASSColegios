from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Permission, RolePermission


async def role_has_permission(db: AsyncSession, role_id: int, code: str) -> bool:
    """RBAC evaluado en backend contra la base de datos, nunca confiando en

    lo que envía el frontend (ver SECURITY.md). Una consulta indexada barata:
    el volumen de roles/permisos es mínimo.
    """
    stmt = (
        select(RolePermission.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(RolePermission.role_id == role_id, Permission.code == code)
        .limit(1)
    )
    result = await db.execute(stmt)
    return result.first() is not None
