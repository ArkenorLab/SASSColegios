from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.core.tokens import generate_token, verify_token
from app.db.enums import AuditResult, StudentStatus, UserStatus
from app.db.models import Student, User
from app.domain.students import can_transition
from app.infrastructure.email import get_email_sender
from app.repositories import roles as roles_repo
from app.repositories import students as students_repo
from app.repositories import users as users_repo
from app.services.audit import record_audit_event

ACCOUNT_ACTIVATION_SALT = "student-account-activation"
ACCOUNT_ACTIVATION_TTL_SECONDS = 48 * 60 * 60


class StudentServiceError(Exception):
    pass


class DuplicateStudentError(StudentServiceError):
    pass


class InvalidTransitionError(StudentServiceError):
    pass


class AccountAlreadyExistsError(StudentServiceError):
    pass


class InvalidActivationTokenError(StudentServiceError):
    pass


async def create_student(
    db: AsyncSession,
    *,
    institution_id: int,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> Student:
    if fields.get("doc_number"):
        existing = await students_repo.get_by_document(
            db, institution_id, fields.get("doc_type"), fields["doc_number"]
        )
        if existing is not None:
            raise DuplicateStudentError("Ya existe un estudiante con ese documento.")

    student = Student(institution_id=institution_id, **fields)
    db.add(student)
    await db.flush()
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="student_created",
        resource_type="student",
        resource_id=student.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return student


async def update_student(
    db: AsyncSession,
    *,
    student: Student,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> Student:
    for key, value in fields.items():
        setattr(student, key, value)

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="student_updated",
        resource_type="student",
        resource_id=student.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"fields": sorted(fields)},
    )
    return student


async def change_status(
    db: AsyncSession,
    *,
    student: Student,
    target: StudentStatus,
    actor: User,
    ip_address: str | None,
) -> Student:
    if not can_transition(student.status, target):
        raise InvalidTransitionError(
            f"No se puede pasar de {student.status.value} a {target.value}."
        )

    previous = student.status
    student.status = target
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="student_status_changed",
        resource_type="student",
        resource_id=student.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"from": previous.value, "to": target.value},
    )
    return student


async def soft_delete_student(
    db: AsyncSession, *, student: Student, actor: User, ip_address: str | None
) -> None:
    if student.status != StudentStatus.PREINSCRITO:
        raise StudentServiceError(
            "Solo se pueden eliminar estudiantes preinscritos sin historial. "
            "Para los demás casos, usa el cambio de estado a RETIRADO."
        )

    student.deleted_at = datetime.now(UTC)
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="student_deleted",
        resource_type="student",
        resource_id=student.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )


async def request_account_creation(
    db: AsyncSession, *, student: Student, actor: User, ip_address: str | None
) -> None:
    """Mismo flujo exacto que `app.services.guardians.request_account_

    creation` — un enlace de un solo uso (48h) para que el propio
    estudiante defina su contraseña, nunca una temporal generada por el
    sistema.
    """
    if student.user_id is not None:
        raise AccountAlreadyExistsError("Este estudiante ya tiene una cuenta activa.")
    if not student.email:
        raise StudentServiceError("El estudiante no tiene un correo registrado.")
    if await users_repo.get_by_email(db, student.email) is not None:
        raise AccountAlreadyExistsError("Ya existe una cuenta con ese correo.")

    token = generate_token({"student_id": student.id}, salt=ACCOUNT_ACTIVATION_SALT)
    await get_email_sender().send(
        to=student.email,
        subject="Activa tu cuenta — Happy Face",
        body=(
            "Usa este enlace de activación para crear tu contraseña (vence en 48 horas): "
            f"{token}"
        ),
    )
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="student_account_activation_requested",
        resource_type="student",
        resource_id=student.id,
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

    student = await db.get(Student, payload["student_id"])
    if student is None or student.user_id is not None or not student.email:
        raise InvalidActivationTokenError("El enlace de activación no es válido o venció.")
    if await users_repo.get_by_email(db, student.email) is not None:
        raise AccountAlreadyExistsError("Ya existe una cuenta con ese correo.")

    role = await roles_repo.get_by_name(db, "ESTUDIANTE", student.institution_id)
    assert role is not None
    user = User(
        institution_id=student.institution_id,
        email=student.email,
        password_hash=hash_password(password),
        role_id=role.id,
        status=UserStatus.ACTIVO,
        must_change_password=False,
    )
    db.add(user)
    await db.flush()

    student.user_id = user.id
    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="student_account_activated",
        resource_type="student",
        resource_id=student.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return user
