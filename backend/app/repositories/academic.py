from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AcademicPeriod, AcademicYear, Course, DocumentType, Grade


async def list_academic_years(db: AsyncSession, institution_id: int) -> list[AcademicYear]:
    stmt = (
        select(AcademicYear)
        .where(AcademicYear.institution_id == institution_id)
        .order_by(AcademicYear.year.desc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_academic_year(
    db: AsyncSession, institution_id: int, year_id: int
) -> AcademicYear | None:
    stmt = select(AcademicYear).where(
        AcademicYear.institution_id == institution_id, AcademicYear.id == year_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_current_academic_year(db: AsyncSession, institution_id: int) -> AcademicYear | None:
    stmt = select(AcademicYear).where(
        AcademicYear.institution_id == institution_id, AcademicYear.is_current.is_(True)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_academic_year_by_year(
    db: AsyncSession, institution_id: int, year: int
) -> AcademicYear | None:
    stmt = select(AcademicYear).where(
        AcademicYear.institution_id == institution_id, AcademicYear.year == year
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_period(
    db: AsyncSession, academic_year_id: int, period_id: int
) -> AcademicPeriod | None:
    stmt = select(AcademicPeriod).where(
        AcademicPeriod.academic_year_id == academic_year_id, AcademicPeriod.id == period_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_periods(db: AsyncSession, academic_year_id: int) -> list[AcademicPeriod]:
    stmt = (
        select(AcademicPeriod)
        .where(AcademicPeriod.academic_year_id == academic_year_id)
        .order_by(AcademicPeriod.order)
    )
    return list((await db.execute(stmt)).scalars().all())


async def list_grades(db: AsyncSession, institution_id: int) -> list[Grade]:
    stmt = select(Grade).where(Grade.institution_id == institution_id).order_by(Grade.order)
    return list((await db.execute(stmt)).scalars().all())


async def get_grade(db: AsyncSession, institution_id: int, grade_id: int) -> Grade | None:
    stmt = select(Grade).where(Grade.institution_id == institution_id, Grade.id == grade_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_grade_by_name(db: AsyncSession, institution_id: int, name: str) -> Grade | None:
    stmt = select(Grade).where(Grade.institution_id == institution_id, Grade.name == name)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_courses(
    db: AsyncSession,
    *,
    institution_id: int,
    academic_year_id: int | None = None,
    grade_id: int | None = None,
) -> list[Course]:
    stmt = (
        select(Course)
        .join(Grade, Grade.id == Course.grade_id)
        .where(Grade.institution_id == institution_id)
    )
    if academic_year_id is not None:
        stmt = stmt.where(Course.academic_year_id == academic_year_id)
    if grade_id is not None:
        stmt = stmt.where(Course.grade_id == grade_id)
    stmt = stmt.order_by(Course.name)
    return list((await db.execute(stmt)).scalars().all())


async def get_course(db: AsyncSession, institution_id: int, course_id: int) -> Course | None:
    stmt = (
        select(Course)
        .join(Grade, Grade.id == Course.grade_id)
        .where(Grade.institution_id == institution_id, Course.id == course_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_course_by_name(
    db: AsyncSession, grade_id: int, academic_year_id: int, name: str
) -> Course | None:
    stmt = select(Course).where(
        Course.grade_id == grade_id,
        Course.academic_year_id == academic_year_id,
        Course.name == name,
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_document_types(db: AsyncSession, institution_id: int) -> list[DocumentType]:
    stmt = (
        select(DocumentType)
        .where(DocumentType.institution_id == institution_id)
        .order_by(DocumentType.name)
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_document_type(
    db: AsyncSession, institution_id: int, document_type_id: int
) -> DocumentType | None:
    stmt = select(DocumentType).where(
        DocumentType.institution_id == institution_id, DocumentType.id == document_type_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()
