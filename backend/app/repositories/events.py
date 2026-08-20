from sqlalchemy import ColumnElement, Select, func, select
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
    db: AsyncSession,
    institution_id: int,
    *,
    status: EventStatus | None = None,
    visibility_filter: ColumnElement[bool] | None = None,
    page: int,
    page_size: int,
) -> tuple[list[Event], int]:
    """`visibility_filter` deja que el service arme la regla de visibilidad

    (distinta para un PADRE, ver `app.services.events.list_visible_events`)
    como una expresión de SQLAlchemy — así el filtro corre en la base de
    datos, antes del `LIMIT`/`OFFSET`, en vez de traer todo a Python: la
    página 1 de un PADRE cuenta y pagina solo sobre lo que ese PADRE puede
    ver, nunca sobre el total de la institución.
    """
    stmt = select(Event).where(Event.institution_id == institution_id)
    if status is not None:
        stmt = stmt.where(Event.status == status)
    if visibility_filter is not None:
        stmt = stmt.where(visibility_filter)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    # Desempate por `id` para eventos del mismo día — sin esto, dos
    # eventos con la misma `event_date` no tienen un orden determinístico
    # entre páginas (ver el mismo motivo en `app.repositories.gallery`).
    stmt = _with_relations(stmt).order_by(Event.event_date.desc(), Event.id.desc())
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total
