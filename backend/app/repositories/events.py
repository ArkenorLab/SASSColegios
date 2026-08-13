from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.enums import EventStatus
from app.db.models import Event


def _with_relations(stmt: Select) -> Select:
    return stmt.options(selectinload(Event.courses))


async def get_by_id(db: AsyncSession, institution_id: int, event_id: int) -> Event | None:
    stmt = _with_relations(
        select(Event).where(Event.institution_id == institution_id, Event.id == event_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_for_institution(
    db: AsyncSession, institution_id: int, *, status: EventStatus | None = None
) -> list[Event]:
    stmt = _with_relations(select(Event).where(Event.institution_id == institution_id))
    if status is not None:
        stmt = stmt.where(Event.status == status)
    stmt = stmt.order_by(Event.event_date.desc())
    return list((await db.execute(stmt)).scalars().all())
