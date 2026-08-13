from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Role


async def list_all(db: AsyncSession) -> list[Role]:
    stmt = select(Role).options(selectinload(Role.permissions)).order_by(Role.name)
    return list((await db.execute(stmt)).scalars().all())


async def get_by_name(db: AsyncSession, name: str) -> Role | None:
    stmt = select(Role).where(Role.name == name)
    return (await db.execute(stmt)).scalar_one_or_none()
