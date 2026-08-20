from datetime import datetime

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.enums import MediaType
from app.db.models import Album, Media


def _with_relations(stmt: Select) -> Select:
    return stmt.options(selectinload(Album.courses))


async def get_by_id(db: AsyncSession, institution_id: int, album_id: int) -> Album | None:
    stmt = _with_relations(
        select(Album).where(Album.institution_id == institution_id, Album.id == album_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_for_institution(
    db: AsyncSession,
    institution_id: int,
    *,
    visibility_filter: ColumnElement[bool] | None = None,
    page: int,
    page_size: int,
) -> tuple[list[Album], int]:
    """`visibility_filter` — mismo motivo que en `app.repositories.events.

    list_for_institution`: la regla de visibilidad de un PADRE se resuelve
    en SQL, antes del `LIMIT`/`OFFSET`, para que la página y el `total`
    reflejen solo lo que ese PADRE puede ver.
    """
    stmt = select(Album).where(Album.institution_id == institution_id)
    if visibility_filter is not None:
        stmt = stmt.where(visibility_filter)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    # Desempate por `id` (mismo motivo que en `app.repositories.messaging.
    # list_all_for_institution`): dos filas creadas en la misma transacción
    # comparten el `now()` de Postgres (fija al inicio de la transacción,
    # no al momento de cada INSERT), así que `created_at` solo no alcanza
    # para un orden determinístico entre ellas.
    stmt = _with_relations(stmt).order_by(Album.created_at.desc(), Album.id.desc())
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total


async def list_media(
    db: AsyncSession, album_id: int, *, page: int, page_size: int
) -> tuple[list[Media], int]:
    base = select(Media).where(Media.album_id == album_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = (
        base.order_by(Media.uploaded_at.desc(), Media.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total


async def get_media(db: AsyncSession, album_id: int, media_id: int) -> Media | None:
    stmt = select(Media).where(Media.album_id == album_id, Media.id == media_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_media(
    db: AsyncSession,
    *,
    album_id: int,
    media_type: MediaType,
    file_url: str,
    uploaded_by_user_id: int,
    uploaded_at: datetime,
) -> Media:
    media = Media(
        album_id=album_id,
        media_type=media_type,
        file_url=file_url,
        uploaded_by_user_id=uploaded_by_user_id,
        uploaded_at=uploaded_at,
    )
    db.add(media)
    await db.flush()
    return media
