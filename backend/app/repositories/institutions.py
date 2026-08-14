from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Institution


async def get_by_slug(db: AsyncSession, slug: str) -> Institution | None:
    stmt = select(Institution).where(Institution.slug == slug)
    return (await db.execute(stmt)).scalar_one_or_none()


async def slug_exists(db: AsyncSession, slug: str) -> bool:
    return await get_by_slug(db, slug) is not None
