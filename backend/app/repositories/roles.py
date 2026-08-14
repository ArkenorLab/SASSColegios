from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Permission, Role, RolePermission


async def list_all(db: AsyncSession) -> list[Role]:
    stmt = select(Role).options(selectinload(Role.permissions)).order_by(Role.name)
    return list((await db.execute(stmt)).scalars().all())


async def get_by_name(db: AsyncSession, name: str) -> Role | None:
    stmt = select(Role).where(Role.name == name)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_id(db: AsyncSession, role_id: int) -> Role | None:
    stmt = select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_by_codes(db: AsyncSession, codes: list[str]) -> list[Permission]:
    stmt = select(Permission).where(Permission.code.in_(codes))
    return list((await db.execute(stmt)).scalars().all())


async def any_other_role_has_permission(
    db: AsyncSession, *, exclude_role_id: int, code: str
) -> bool:
    subquery = (
        select(Role.id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(Permission.code == code, Role.id != exclude_role_id)
    )
    stmt = select(exists(subquery))
    return bool((await db.execute(stmt)).scalar())
