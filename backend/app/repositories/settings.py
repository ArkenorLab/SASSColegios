from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Setting


async def get_value(db: AsyncSession, institution_id: int, key: str) -> dict | None:
    stmt = select(Setting.value).where(Setting.institution_id == institution_id, Setting.key == key)
    row = (await db.execute(stmt)).first()
    return row[0] if row else None


async def set_value(db: AsyncSession, institution_id: int, key: str, value: dict) -> Setting:
    stmt = select(Setting).where(Setting.institution_id == institution_id, Setting.key == key)
    setting = (await db.execute(stmt)).scalar_one_or_none()
    if setting is None:
        setting = Setting(institution_id=institution_id, key=key, value=value)
        db.add(setting)
    else:
        setting.value = value
    await db.flush()
    return setting
