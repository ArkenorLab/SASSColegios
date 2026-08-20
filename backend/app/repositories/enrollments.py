from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.enums import EnrollmentStatus
from app.db.models import (
    AcademicYear,
    Course,
    Enrollment,
    EnrollmentDocument,
    Grade,
    Student,
    StudentGuardian,
)


async def get_by_id(db: AsyncSession, institution_id: int, enrollment_id: int) -> Enrollment | None:
    stmt = (
        select(Enrollment)
        .join(Student, Student.id == Enrollment.student_id)
        .where(Student.institution_id == institution_id, Enrollment.id == enrollment_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_student_and_year(
    db: AsyncSession, student_id: int, academic_year_id: int
) -> Enrollment | None:
    stmt = select(Enrollment).where(
        Enrollment.student_id == student_id, Enrollment.academic_year_id == academic_year_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_for_student(db: AsyncSession, student_id: int) -> list[Enrollment]:
    stmt = (
        select(Enrollment)
        .where(Enrollment.student_id == student_id)
        .order_by(Enrollment.academic_year_id.desc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def list_for_student_with_grade(
    db: AsyncSession, student_id: int
) -> list[tuple[Enrollment, AcademicYear, Grade]]:
    """Historial de matrículas de un estudiante con el año académico y el

    grado cursado en cada una — usado para certificados por año (Fase 22).
    El grado no vive en `Enrollment` directamente: se resuelve vía
    `Enrollment.course_id -> Course.grade_id -> Grade`.
    """
    stmt = (
        select(Enrollment, AcademicYear, Grade)
        .join(AcademicYear, AcademicYear.id == Enrollment.academic_year_id)
        .join(Course, Course.id == Enrollment.course_id)
        .join(Grade, Grade.id == Course.grade_id)
        .where(Enrollment.student_id == student_id, Enrollment.deleted_at.is_(None))
        .order_by(AcademicYear.year)
    )
    return [(row[0], row[1], row[2]) for row in (await db.execute(stmt)).all()]


async def search(
    db: AsyncSession,
    *,
    institution_id: int,
    guardian_id: int | None,
    academic_year_id: int | None,
    course_id: int | None,
    status: EnrollmentStatus | None,
    page: int,
    page_size: int,
) -> tuple[list[Enrollment], int]:
    stmt = (
        select(Enrollment)
        .join(Student, Student.id == Enrollment.student_id)
        .where(Student.institution_id == institution_id)
    )

    if guardian_id is not None:
        stmt = stmt.join(StudentGuardian, StudentGuardian.student_id == Student.id).where(
            StudentGuardian.guardian_id == guardian_id
        )
    if academic_year_id is not None:
        stmt = stmt.where(Enrollment.academic_year_id == academic_year_id)
    if course_id is not None:
        stmt = stmt.where(Enrollment.course_id == course_id)
    if status is not None:
        stmt = stmt.where(Enrollment.status == status)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = stmt.order_by(Enrollment.id.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total


async def list_course_ids_for_guardian(db: AsyncSession, guardian_id: int) -> set[int]:
    """Cursos donde el acudiente tiene al menos un hijo matriculado (no

    eliminado) — usado para filtrar contenido con visibilidad
    `CURSOS_ESPECIFICOS` (eventos/galería, Fase 12) sin hacer N+1 queries
    por cada elemento de una lista.
    """
    stmt = (
        select(Enrollment.course_id)
        .join(Student, Student.id == Enrollment.student_id)
        .join(StudentGuardian, StudentGuardian.student_id == Student.id)
        .where(StudentGuardian.guardian_id == guardian_id, Enrollment.deleted_at.is_(None))
        .distinct()
    )
    return {row[0] for row in (await db.execute(stmt)).all()}


async def list_course_ids_for_student(db: AsyncSession, student_id: int) -> set[int]:
    """Cursos donde el propio estudiante está matriculado (no eliminado) —

    equivalente a `list_course_ids_for_guardian` pero para el rol
    ESTUDIANTE (Fase 38): acá no hace falta el `JOIN` a `StudentGuardian`,
    el estudiante es el dueño directo de su matrícula.
    """
    stmt = select(Enrollment.course_id).where(
        Enrollment.student_id == student_id, Enrollment.deleted_at.is_(None)
    )
    return {row[0] for row in (await db.execute(stmt)).all()}


async def list_documents(db: AsyncSession, enrollment_id: int) -> list[EnrollmentDocument]:
    stmt = (
        select(EnrollmentDocument)
        .options(selectinload(EnrollmentDocument.document_type))
        .where(EnrollmentDocument.enrollment_id == enrollment_id)
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_document(
    db: AsyncSession, enrollment_id: int, document_type_id: int
) -> EnrollmentDocument | None:
    stmt = select(EnrollmentDocument).where(
        EnrollmentDocument.enrollment_id == enrollment_id,
        EnrollmentDocument.document_type_id == document_type_id,
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_document_with_type(
    db: AsyncSession, enrollment_id: int, document_type_id: int
) -> EnrollmentDocument | None:
    stmt = (
        select(EnrollmentDocument)
        .options(selectinload(EnrollmentDocument.document_type))
        .where(
            EnrollmentDocument.enrollment_id == enrollment_id,
            EnrollmentDocument.document_type_id == document_type_id,
        )
    )
    return (await db.execute(stmt)).scalar_one_or_none()
