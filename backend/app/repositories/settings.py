from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Setting


async def get_value(db: AsyncSession, institution_id: int, key: str) -> dict | None:
    stmt = select(Setting.value).where(Setting.institution_id == institution_id, Setting.key == key)
    row = (await db.execute(stmt)).first()
    return row[0] if row else None
