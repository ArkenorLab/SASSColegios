from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import StudentStatus
from app.db.models import Student, StudentGuardian
from app.domain.students import age_range_to_birth_date_bounds


def _base_query(institution_id: int) -> Select:
    return select(Student).where(
        Student.institution_id == institution_id, Student.deleted_at.is_(None)
    )


async def get_by_id(db: AsyncSession, institution_id: int, student_id: int) -> Student | None:
    stmt = _base_query(institution_id).where(Student.id == student_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_user_id(db: AsyncSession, user_id: int) -> Student | None:
    stmt = select(Student).where(Student.user_id == user_id, Student.deleted_at.is_(None))
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_document(
    db: AsyncSession, institution_id: int, doc_type: str | None, doc_number: str | None
) -> Student | None:
    stmt = _base_query(institution_id).where(
        Student.doc_type == doc_type, Student.doc_number == doc_number
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def search(
    db: AsyncSession,
    *,
    institution_id: int,
    guardian_id: int | None,
    q: str | None,
    status: StudentStatus | None,
    min_age: int | None,
    max_age: int | None,
    page: int,
    page_size: int,
) -> tuple[list[Student], int]:
    stmt = _base_query(institution_id)

    if guardian_id is not None:
        stmt = stmt.join(StudentGuardian, StudentGuardian.student_id == Student.id).where(
            StudentGuardian.guardian_id == guardian_id
        )

    if q:
        pattern = f"%{q.strip().lower()}%"
        full_name = func.lower(Student.first_name + " " + Student.last_name)
        stmt = stmt.where(full_name.like(pattern) | func.lower(Student.doc_number).like(pattern))

    if status is not None:
        stmt = stmt.where(Student.status == status)

    birth_date_gt, birth_date_lte = age_range_to_birth_date_bounds(min_age, max_age)
    if birth_date_gt is not None:
        stmt = stmt.where(Student.birth_date > birth_date_gt)
    if birth_date_lte is not None:
        stmt = stmt.where(Student.birth_date <= birth_date_lte)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = (
        stmt.order_by(Student.last_name, Student.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total
