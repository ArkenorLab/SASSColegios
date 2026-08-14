from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult, StudentStatus
from app.db.models import Student, User
from app.domain.students import can_transition
from app.repositories import students as students_repo
from app.services.audit import record_audit_event


class StudentServiceError(Exception):
    pass


class DuplicateStudentError(StudentServiceError):
    pass


class InvalidTransitionError(StudentServiceError):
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
