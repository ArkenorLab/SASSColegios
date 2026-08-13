from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Guardian


def _base_query(institution_id: int) -> Select:
    return select(Guardian).where(Guardian.institution_id == institution_id)


async def get_by_user_id(db: AsyncSession, user_id: int) -> Guardian | None:
    return (
        await db.execute(select(Guardian).where(Guardian.user_id == user_id))
    ).scalar_one_or_none()


async def get_by_id(db: AsyncSession, institution_id: int, guardian_id: int) -> Guardian | None:
    stmt = _base_query(institution_id).where(Guardian.id == guardian_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_document(
    db: AsyncSession, institution_id: int, doc_type: str, doc_number: str
) -> Guardian | None:
    stmt = _base_query(institution_id).where(
        Guardian.doc_type == doc_type, Guardian.doc_number == doc_number
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def search(
    db: AsyncSession, *, institution_id: int, q: str | None, page: int, page_size: int
) -> tuple[list[Guardian], int]:
    stmt = _base_query(institution_id)

    if q:
        pattern = f"%{q.strip().lower()}%"
        full_name = func.lower(Guardian.first_name + " " + Guardian.last_name)
        stmt = stmt.where(full_name.like(pattern) | func.lower(Guardian.doc_number).like(pattern))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = (
        stmt.order_by(Guardian.last_name, Guardian.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total
