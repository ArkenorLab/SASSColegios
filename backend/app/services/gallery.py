import secrets
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import AlbumPrivacy, AuditResult, MediaType
from app.db.models import Album, AlbumCourse, Media, User
from app.infrastructure.storage import get_file_storage
from app.repositories import enrollments as enrollments_repo
from app.repositories import gallery as gallery_repo
from app.repositories import guardians as guardians_repo
from app.repositories import students as students_repo
from app.services.audit import record_audit_event


async def create_album(
    db: AsyncSession,
    *,
    institution_id: int,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> Album:
    course_ids = fields.pop("course_ids", [])
    album = Album(institution_id=institution_id, created_by_user_id=actor.id, **fields)
    db.add(album)
    await db.flush()

    for course_id in course_ids:
        db.add(AlbumCourse(album_id=album.id, course_id=course_id))
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="album_created",
        resource_type="album",
        resource_id=album.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    album_with_courses = await gallery_repo.get_by_id(db, institution_id, album.id)
    assert album_with_courses is not None
    return album_with_courses


async def _padre_visibility_filter(db: AsyncSession, user: User) -> ColumnElement[bool]:
    """Misma regla que `app.services.events._padre_visibility_filter`,

    resuelta en SQL para poder paginar de verdad (Fase 36) — ver ese
    servicio para el razonamiento completo.
    """
    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        return Album.privacy == AlbumPrivacy.PUBLICO

    course_ids = await enrollments_repo.list_course_ids_for_guardian(db, guardian.id)
    conditions = [
        Album.privacy == AlbumPrivacy.PUBLICO,
        Album.privacy == AlbumPrivacy.SOLO_PADRES,
    ]
    if course_ids:
        conditions.append(
            and_(
                Album.privacy == AlbumPrivacy.CURSOS_ESPECIFICOS,
                Album.id.in_(
                    select(AlbumCourse.album_id).where(AlbumCourse.course_id.in_(course_ids))
                ),
            )
        )
    return or_(*conditions)


async def _estudiante_visibility_filter(db: AsyncSession, user: User) -> ColumnElement[bool]:
    """Mismo motivo que `app.services.events._estudiante_visibility_

    filter`: un ESTUDIANTE nunca ve `SOLO_PADRES`, sin importar su
    matrícula.
    """
    student = await students_repo.get_by_user_id(db, user.id)
    if student is None:
        return Album.privacy == AlbumPrivacy.PUBLICO

    course_ids = await enrollments_repo.list_course_ids_for_student(db, student.id)
    conditions = [Album.privacy == AlbumPrivacy.PUBLICO]
    if course_ids:
        conditions.append(
            and_(
                Album.privacy == AlbumPrivacy.CURSOS_ESPECIFICOS,
                Album.id.in_(
                    select(AlbumCourse.album_id).where(AlbumCourse.course_id.in_(course_ids))
                ),
            )
        )
    return or_(*conditions)


async def list_visible_albums(
    db: AsyncSession, *, user: User, page: int, page_size: int
) -> tuple[list[Album], int]:
    visibility_filter = None
    if user.role.name == "PADRE":
        visibility_filter = await _padre_visibility_filter(db, user)
    elif user.role.name == "ESTUDIANTE":
        visibility_filter = await _estudiante_visibility_filter(db, user)
    return await gallery_repo.list_for_institution(
        db,
        require_institution_id(user),
        visibility_filter=visibility_filter,
        page=page,
        page_size=page_size,
    )


async def upload_media(
    db: AsyncSession,
    *,
    album: Album,
    content: bytes,
    media_type: MediaType,
    actor: User,
    ip_address: str | None,
) -> Media:
    key = f"gallery/{album.institution_id}/{album.id}/{secrets.token_hex(16)}"
    await get_file_storage().save(key=key, content=content)

    media = await gallery_repo.create_media(
        db,
        album_id=album.id,
        media_type=media_type,
        file_url=key,
        uploaded_by_user_id=actor.id,
        uploaded_at=datetime.now(UTC),
    )

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=album.institution_id,
        action="media_uploaded",
        resource_type="media",
        resource_id=media.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"album_id": album.id},
    )
    return media
