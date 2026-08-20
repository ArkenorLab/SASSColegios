from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import Score, Student, Subject, TeacherAssignment, User
from app.repositories import grading as grading_repo
from app.repositories import users as users_repo
from app.services.audit import record_audit_event
from app.services.authorization import user_can_grade


class GradingServiceError(Exception):
    pass


class SubjectNameTakenError(GradingServiceError):
    pass


class TeacherAssignmentError(GradingServiceError):
    pass


class GradeDeniedError(GradingServiceError):
    pass


class NoEnrollmentForPeriodError(GradingServiceError):
    pass


async def create_subject(
    db: AsyncSession, *, institution_id: int, name: str, actor: User, ip_address: str | None
) -> Subject:
    if await grading_repo.get_subject_by_name(db, institution_id, name) is not None:
        raise SubjectNameTakenError(f"Ya existe una materia llamada '{name}'.")

    subject = await grading_repo.create_subject(db, institution_id=institution_id, name=name)
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="subject_created",
        resource_type="subject",
        resource_id=subject.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return subject


async def list_subjects(db: AsyncSession, institution_id: int) -> list[Subject]:
    return await grading_repo.list_subjects(db, institution_id)


async def assign_teacher(
    db: AsyncSession,
    *,
    institution_id: int,
    course_id: int,
    subject_id: int,
    teacher_user_id: int,
    actor: User,
    ip_address: str | None,
) -> TeacherAssignment:
    if await grading_repo.get_course_in_institution(db, institution_id, course_id) is None:
        raise TeacherAssignmentError("Curso no encontrado en esta institución.")
    if await grading_repo.get_subject_by_id(db, institution_id, subject_id) is None:
        raise TeacherAssignmentError("Materia no encontrada en esta institución.")

    teacher = await users_repo.get_by_id_with_role(db, teacher_user_id)
    if teacher is None or teacher.institution_id != institution_id:
        raise TeacherAssignmentError("Docente no encontrado en esta institución.")
    if teacher.role.name != "DOCENTE":
        raise TeacherAssignmentError("Ese usuario no tiene el rol Docente.")

    existing = await grading_repo.get_teacher_assignment(
        db, course_id=course_id, subject_id=subject_id, teacher_user_id=teacher_user_id
    )
    if existing is not None:
        # Idempotente a propósito (mismo criterio que `get_or_create_
        # conversation_for_padre`): reasignar lo mismo dos veces no debería
        # ser un error para quien está armando la malla de un año nuevo.
        return existing

    assignment = await grading_repo.create_teacher_assignment(
        db, course_id=course_id, subject_id=subject_id, teacher_user_id=teacher_user_id
    )
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="teacher_assigned",
        resource_type="teacher_assignment",
        resource_id=assignment.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={
            "course_id": course_id,
            "subject_id": subject_id,
            "teacher_user_id": teacher_user_id,
        },
    )
    return assignment


async def list_my_assignments(db: AsyncSession, teacher_user_id: int) -> list[TeacherAssignment]:
    return await grading_repo.list_assignments_for_teacher(db, teacher_user_id)


async def list_assignments(
    db: AsyncSession, institution_id: int, *, course_id: int | None = None
) -> list[tuple[TeacherAssignment, str]]:
    return await grading_repo.list_assignments_for_institution(
        db, institution_id, course_id=course_id
    )


async def get_roster_with_scores(
    db: AsyncSession,
    *,
    course_id: int,
    subject_id: int,
    academic_period_id: int,
    actor: User,
) -> list[tuple[Student, Score | None]]:
    if not await user_can_grade(db, actor, course_id=course_id, subject_id=subject_id):
        raise GradeDeniedError("No tiene acceso a esta combinación de curso y materia.")
    return await grading_repo.list_roster_with_scores(
        db, course_id=course_id, subject_id=subject_id, academic_period_id=academic_period_id
    )


async def set_score(
    db: AsyncSession,
    *,
    student: Student,
    subject_id: int,
    academic_period_id: int,
    value: Decimal,
    comments: str | None,
    actor: User,
    ip_address: str | None,
) -> Score:
    enrollment = await grading_repo.get_enrollment_for_period(
        db, student_id=student.id, academic_period_id=academic_period_id
    )
    if enrollment is None:
        raise NoEnrollmentForPeriodError(
            "El estudiante no tiene matrícula para el año académico de ese periodo."
        )

    if not await user_can_grade(db, actor, course_id=enrollment.course_id, subject_id=subject_id):
        raise GradeDeniedError("No puede calificar esta combinación de curso y materia.")

    score = await grading_repo.upsert_score(
        db,
        student_id=student.id,
        course_id=enrollment.course_id,
        subject_id=subject_id,
        academic_period_id=academic_period_id,
        value=value,
        comments=comments,
        graded_by_user_id=actor.id,
    )
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="score_recorded",
        resource_type="score",
        resource_id=score.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={
            "subject_id": subject_id,
            "academic_period_id": academic_period_id,
            "value": str(value),
        },
    )
    return score


async def list_scores_for_student(db: AsyncSession, student_id: int) -> list[Score]:
    return await grading_repo.list_scores_for_student(db, student_id)
