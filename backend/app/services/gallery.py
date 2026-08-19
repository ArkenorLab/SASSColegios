import secrets
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import AlbumPrivacy, AuditResult, MediaType
from app.db.models import Album, AlbumCourse, Media, User
from app.infrastructure.storage import get_file_storage
from app.repositories import enrollments as enrollments_repo
from app.repositories import gallery as gallery_repo
from app.repositories import guardians as guardians_repo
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


async def list_visible_albums(db: AsyncSession, *, user: User) -> list[Album]:
    """Misma regla de una sola pasada que `list_visible_events` — ver ese

    servicio para el razonamiento completo.
    """
    albums = await gallery_repo.list_for_institution(db, require_institution_id(user))

    if user.role.name != "PADRE":
        return albums

    # `PUBLICO` es visible sin excepción, incluso sin `Guardian` vinculado —
    # ver `user_can_view_album`/`user_can_view_event` para el razonamiento
    # completo (mismo principio anti-BOLA del incidente de la Fase 5).
    guardian = await guardians_repo.get_by_user_id(db, user.id)
    guardian_course_ids = (
        await enrollments_repo.list_course_ids_for_guardian(db, guardian.id)
        if guardian is not None
        else set()
    )

    visible = []
    for album in albums:
        if album.privacy == AlbumPrivacy.PUBLICO:
            visible.append(album)
        elif guardian is None:
            continue
        elif album.privacy == AlbumPrivacy.SOLO_PADRES:
            visible.append(album)
        elif any(c.course_id in guardian_course_ids for c in album.courses):
            visible.append(album)
    return visible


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
