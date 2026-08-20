from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult, InstitutionStatus, InstitutionType
from app.db.models import Institution, User
from app.repositories import institutions as institutions_repo
from app.repositories import platform as platform_repo
from app.schemas.platform import PlatformAuditLogPublic, PlatformInstitutionPublic
from app.services.audit import record_audit_event


class PlatformServiceError(Exception):
    pass


class InstitutionNotFoundError(PlatformServiceError):
    pass


async def list_institutions_with_directors(db: AsyncSession) -> list[PlatformInstitutionPublic]:
    institutions = await platform_repo.list_all_institutions(db)
    directors = await platform_repo.list_all_directors(db)

    emails_by_institution: dict[int, list[str]] = {}
    for director in directors:
        assert director.institution_id is not None, "un Director siempre tiene institución"
        emails_by_institution.setdefault(director.institution_id, []).append(director.email)

    return [
        PlatformInstitutionPublic.from_model(inst, emails_by_institution.get(inst.id, []))
        for inst in institutions
    ]


async def set_institution_status(
    db: AsyncSession,
    *,
    institution_id: int,
    status: InstitutionStatus,
    actor: User,
    ip_address: str | None,
) -> PlatformInstitutionPublic:
    institution: Institution | None = await institutions_repo.get_by_id(db, institution_id)
    if institution is None:
        raise InstitutionNotFoundError(f"Institución {institution_id} no encontrada.")

    old_status = institution.status
    institution.status = status
    await db.flush()

    # `institution_id` acá es la institución AFECTADA, no la del actor (el
    # Super Admin no tiene una propia) — a propósito, para que el Director
    # de esa institución vea este evento en su propio log de auditoría.
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution.id,
        action="institution_status_changed",
        resource_type="institution",
        resource_id=institution.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"old": old_status.value, "new": status.value},
    )

    directors = await platform_repo.list_all_directors(db)
    director_emails = [d.email for d in directors if d.institution_id == institution.id]
    return PlatformInstitutionPublic.from_model(institution, director_emails)


async def update_institution(
    db: AsyncSession,
    *,
    institution_id: int,
    name: str,
    type_: InstitutionType,
    actor: User,
    ip_address: str | None,
) -> PlatformInstitutionPublic:
    institution: Institution | None = await institutions_repo.get_by_id(db, institution_id)
    if institution is None:
        raise InstitutionNotFoundError(f"Institución {institution_id} no encontrada.")

    old = {"name": institution.name, "type": institution.type.value}
    institution.name = name
    institution.type = type_
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution.id,
        action="institution_updated",
        resource_type="institution",
        resource_id=institution.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"old": old, "new": {"name": name, "type": type_.value}},
    )

    directors = await platform_repo.list_all_directors(db)
    director_emails = [d.email for d in directors if d.institution_id == institution.id]
    return PlatformInstitutionPublic.from_model(institution, director_emails)


async def list_audit_logs(
    db: AsyncSession,
    *,
    action: str | None,
    resource_type: str | None,
    page: int,
    page_size: int,
) -> tuple[list[PlatformAuditLogPublic], int]:
    rows, total = await platform_repo.search_all_audit_logs(
        db, action=action, resource_type=resource_type, page=page, page_size=page_size
    )
    items = [
        PlatformAuditLogPublic.from_model(log, user_email=email, institution_name=institution_name)
        for log, email, institution_name in rows
    ]
    return items, total
