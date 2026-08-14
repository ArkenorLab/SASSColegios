from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult, EnrollmentDocumentStatus, EnrollmentStatus, StudentStatus
from app.db.models import Course, Enrollment, EnrollmentDocument, Student, User
from app.domain.enrollments import can_transition
from app.domain.students import can_transition as can_transition_student
from app.repositories import academic as academic_repo
from app.repositories import enrollments as enrollments_repo
from app.services.audit import record_audit_event


class EnrollmentServiceError(Exception):
    pass


class DuplicateEnrollmentError(EnrollmentServiceError):
    pass


class CourseMismatchError(EnrollmentServiceError):
    pass


class InvalidTransitionError(EnrollmentServiceError):
    pass


async def create_enrollment(
    db: AsyncSession,
    *,
    student: Student,
    course: Course,
    academic_year_id: int,
    enrolled_by_guardian_id: int | None,
    actor: User,
    ip_address: str | None,
) -> Enrollment:
    if course.academic_year_id != academic_year_id:
        raise CourseMismatchError("El curso no pertenece al año académico indicado.")

    if await enrollments_repo.get_by_student_and_year(db, student.id, academic_year_id) is not None:
        raise DuplicateEnrollmentError(
            "El estudiante ya tiene una matrícula para ese año académico."
        )

    enrollment = Enrollment(
        student_id=student.id,
        academic_year_id=academic_year_id,
        course_id=course.id,
        enrolled_by_guardian_id=enrolled_by_guardian_id,
        status=EnrollmentStatus.PRE_MATRICULA,
    )
    db.add(enrollment)
    await db.flush()

    # Checklist de documentos requeridos (sección 14 del requerimiento): se
    # crea un registro PENDIENTE por cada tipo de documento activo, listo
    # para que la Fase 9 (Object Storage) le asocie un archivo real.
    document_types = await academic_repo.list_document_types(db, student.institution_id)
    for document_type in document_types:
        if document_type.active:
            db.add(
                EnrollmentDocument(enrollment_id=enrollment.id, document_type_id=document_type.id)
            )

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="enrollment_created",
        resource_type="enrollment",
        resource_id=enrollment.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"student_id": student.id},
    )
    return enrollment


async def change_status(
    db: AsyncSession,
    *,
    enrollment: Enrollment,
    target: EnrollmentStatus,
    actor: User,
    ip_address: str | None,
) -> Enrollment:
    if not can_transition(enrollment.status, target):
        raise InvalidTransitionError(
            f"No se puede pasar de {enrollment.status.value} a {target.value}."
        )

    previous = enrollment.status
    enrollment.status = target

    if target == EnrollmentStatus.MATRICULADO:
        enrollment.enrolled_at = datetime.now(UTC)
        # Confirmar la matrícula también avanza al estudiante de PREINSCRITO
        # a MATRICULADO (sección 13 del requerimiento) — nunca al revés.
        student = await db.get(Student, enrollment.student_id)
        if student is not None and can_transition_student(
            student.status, StudentStatus.MATRICULADO
        ):
            student.status = StudentStatus.MATRICULADO
    elif target == EnrollmentStatus.RETIRADO:
        enrollment.withdrawn_at = datetime.now(UTC)

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="enrollment_status_changed",
        resource_type="enrollment",
        resource_id=enrollment.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"from": previous.value, "to": target.value},
    )
    return enrollment


async def update_document_status(
    db: AsyncSession,
    *,
    document: EnrollmentDocument,
    status: EnrollmentDocumentStatus,
    actor: User,
    ip_address: str | None,
) -> EnrollmentDocument:
    document.status = status
    if status == EnrollmentDocumentStatus.SUBIDO:
        document.uploaded_at = datetime.now(UTC)

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="enrollment_document_status_changed",
        resource_type="enrollment_document",
        resource_id=document.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"status": status.value},
    )
    return document
