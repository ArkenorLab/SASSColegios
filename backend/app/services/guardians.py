from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.core.tokens import generate_token, verify_token
from app.db.enums import AuditResult, GuardianRelationshipType, UserStatus
from app.db.models import Guardian, Student, StudentGuardian, User
from app.infrastructure.email import get_email_sender
from app.repositories import guardians as guardians_repo
from app.repositories import roles as roles_repo
from app.repositories import student_guardians as student_guardians_repo
from app.repositories import users as users_repo
from app.services.audit import record_audit_event

ACCOUNT_ACTIVATION_SALT = "guardian-account-activation"
ACCOUNT_ACTIVATION_TTL_SECONDS = 48 * 60 * 60


class GuardianServiceError(Exception):
    pass


class DuplicateGuardianError(GuardianServiceError):
    pass


class AccountAlreadyExistsError(GuardianServiceError):
    pass


class DuplicateLinkError(GuardianServiceError):
    pass


class InvalidActivationTokenError(GuardianServiceError):
    pass


async def create_guardian(
    db: AsyncSession,
    *,
    institution_id: int,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> Guardian:
    existing = await guardians_repo.get_by_document(
        db, institution_id, fields["doc_type"], fields["doc_number"]
    )
    if existing is not None:
        raise DuplicateGuardianError(
            "Ya existe un acudiente con ese documento. Búscalo antes de crear uno nuevo."
        )

    guardian = Guardian(institution_id=institution_id, **fields)
    db.add(guardian)
    await db.flush()
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="guardian_created",
        resource_type="guardian",
        resource_id=guardian.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return guardian


async def update_guardian(
    db: AsyncSession,
    *,
    guardian: Guardian,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> Guardian:
    for key, value in fields.items():
        setattr(guardian, key, value)

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=guardian.institution_id,
        action="guardian_updated",
        resource_type="guardian",
        resource_id=guardian.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"fields": sorted(fields)},
    )
    return guardian


async def link_student_guardian(
    db: AsyncSession,
    *,
    student: Student,
    guardian: Guardian,
    relationship_type: GuardianRelationshipType,
    is_primary_contact: bool,
    financial_responsible: bool,
    can_pickup: bool,
    actor: User,
    ip_address: str | None,
) -> StudentGuardian:
    existing = await student_guardians_repo.get_link(db, student.id, guardian.id)
    if existing is not None:
        raise DuplicateLinkError("Este acudiente ya está vinculado a este estudiante.")

    link = StudentGuardian(
        student_id=student.id,
        guardian_id=guardian.id,
        relationship_type=relationship_type,
        is_primary_contact=is_primary_contact,
        financial_responsible=financial_responsible,
        can_pickup=can_pickup,
    )
    db.add(link)
    await db.flush()
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="student_guardian_linked",
        resource_type="student_guardian",
        resource_id=link.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"student_id": student.id, "guardian_id": guardian.id},
    )
    return link


async def unlink_student_guardian(
    db: AsyncSession, *, link: StudentGuardian, actor: User, ip_address: str | None
) -> None:
    student_id, guardian_id = link.student_id, link.guardian_id
    await db.delete(link)
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="student_guardian_unlinked",
        resource_type="student_guardian",
        resource_id=None,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"student_id": student_id, "guardian_id": guardian_id},
    )


async def request_account_creation(
    db: AsyncSession, *, guardian: Guardian, actor: User, ip_address: str | None
) -> None:
    if guardian.user_id is not None:
        raise AccountAlreadyExistsError("Este acudiente ya tiene una cuenta activa.")
    if not guardian.email:
        raise GuardianServiceError("El acudiente no tiene un correo registrado.")
    if await users_repo.get_by_email(db, guardian.email) is not None:
        raise AccountAlreadyExistsError("Ya existe una cuenta con ese correo.")

    token = generate_token({"guardian_id": guardian.id}, salt=ACCOUNT_ACTIVATION_SALT)
    await get_email_sender().send(
        to=guardian.email,
        subject="Activa tu cuenta — Happy Face",
        body=(
            "Usa este enlace de activación para crear tu contraseña (vence en 48 horas): "
            f"{token}"
        ),
    )
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=guardian.institution_id,
        action="guardian_account_activation_requested",
        resource_type="guardian",
        resource_id=guardian.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )


async def activate_account(
    db: AsyncSession, *, token: str, password: str, ip_address: str | None
) -> User:
    payload = verify_token(
        token, salt=ACCOUNT_ACTIVATION_SALT, max_age_seconds=ACCOUNT_ACTIVATION_TTL_SECONDS
    )
    if payload is None:
        raise InvalidActivationTokenError("El enlace de activación no es válido o venció.")

    guardian = await db.get(Guardian, payload["guardian_id"])
    if guardian is None or guardian.user_id is not None or not guardian.email:
        raise InvalidActivationTokenError("El enlace de activación no es válido o venció.")
    if await users_repo.get_by_email(db, guardian.email) is not None:
        raise AccountAlreadyExistsError("Ya existe una cuenta con ese correo.")

    role = await roles_repo.get_by_name(db, "PADRE", guardian.institution_id)
    assert role is not None
    user = User(
        institution_id=guardian.institution_id,
        email=guardian.email,
        password_hash=hash_password(password),
        role_id=role.id,
        status=UserStatus.ACTIVO,
        must_change_password=False,
    )
    db.add(user)
    await db.flush()

    guardian.user_id = user.id
    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="guardian_account_activated",
        resource_type="guardian",
        resource_id=guardian.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return user
