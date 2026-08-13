from datetime import datetime

from sqlalchemy import Select, select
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


async def list_for_institution(db: AsyncSession, institution_id: int) -> list[Album]:
    stmt = _with_relations(select(Album).where(Album.institution_id == institution_id)).order_by(
        Album.created_at.desc()
    )
    return list((await db.execute(stmt)).scalars().all())


async def list_media(db: AsyncSession, album_id: int) -> list[Media]:
    stmt = select(Media).where(Media.album_id == album_id).order_by(Media.uploaded_at.desc())
    return list((await db.execute(stmt)).scalars().all())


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
