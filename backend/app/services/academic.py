from typing import Any

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AcademicPeriod, AcademicYear, Course, DocumentType, Grade
from app.repositories import academic as academic_repo


class AcademicServiceError(Exception):
    pass


class DuplicateAcademicYearError(AcademicServiceError):
    pass


class DuplicateGradeError(AcademicServiceError):
    pass


class DuplicateCourseError(AcademicServiceError):
    pass


async def _clear_current_year(db: AsyncSession, institution_id: int) -> None:
    await db.execute(
        update(AcademicYear)
        .where(AcademicYear.institution_id == institution_id)
        .values(is_current=False)
    )


async def create_academic_year(
    db: AsyncSession, *, institution_id: int, fields: dict[str, Any]
) -> AcademicYear:
    if (
        await academic_repo.get_academic_year_by_year(db, institution_id, fields["year"])
        is not None
    ):
        raise DuplicateAcademicYearError("Ya existe un año académico con ese año.")

    if fields.get("is_current"):
        await _clear_current_year(db, institution_id)

    academic_year = AcademicYear(institution_id=institution_id, **fields)
    db.add(academic_year)
    await db.commit()
    return academic_year


async def set_current_academic_year(
    db: AsyncSession, *, academic_year: AcademicYear
) -> AcademicYear:
    await _clear_current_year(db, academic_year.institution_id)
    academic_year.is_current = True
    await db.commit()
    return academic_year


async def create_period(
    db: AsyncSession, *, academic_year: AcademicYear, fields: dict[str, Any]
) -> AcademicPeriod:
    period = AcademicPeriod(academic_year_id=academic_year.id, **fields)
    db.add(period)
    await db.commit()
    return period


async def create_grade(db: AsyncSession, *, institution_id: int, fields: dict[str, Any]) -> Grade:
    if await academic_repo.get_grade_by_name(db, institution_id, fields["name"]) is not None:
        raise DuplicateGradeError("Ya existe un grado con ese nombre.")

    grade = Grade(institution_id=institution_id, **fields)
    db.add(grade)
    await db.commit()
    return grade


async def update_grade(db: AsyncSession, *, grade: Grade, fields: dict[str, Any]) -> Grade:
    for key, value in fields.items():
        setattr(grade, key, value)
    await db.commit()
    return grade


async def create_course(
    db: AsyncSession, *, grade: Grade, academic_year: AcademicYear, fields: dict[str, Any]
) -> Course:
    if (
        await academic_repo.get_course_by_name(db, grade.id, academic_year.id, fields["name"])
        is not None
    ):
        raise DuplicateCourseError("Ya existe un curso con ese nombre para ese grado y año.")

    course = Course(grade_id=grade.id, academic_year_id=academic_year.id, **fields)
    db.add(course)
    await db.commit()
    return course


async def update_course(db: AsyncSession, *, course: Course, fields: dict[str, Any]) -> Course:
    for key, value in fields.items():
        setattr(course, key, value)
    await db.commit()
    return course


async def create_document_type(
    db: AsyncSession, *, institution_id: int, fields: dict[str, Any]
) -> DocumentType:
    document_type = DocumentType(institution_id=institution_id, **fields)
    db.add(document_type)
    await db.commit()
    return document_type


async def update_document_type(
    db: AsyncSession, *, document_type: DocumentType, fields: dict[str, Any]
) -> DocumentType:
    for key, value in fields.items():
        setattr(document_type, key, value)
    await db.commit()
    return document_type
