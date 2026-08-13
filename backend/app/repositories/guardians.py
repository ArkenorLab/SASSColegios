from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Guardian


async def get_by_user_id(db: AsyncSession, user_id: int) -> Guardian | None:
    return (
        await db.execute(select(Guardian).where(Guardian.user_id == user_id))
    ).scalar_one_or_none()
