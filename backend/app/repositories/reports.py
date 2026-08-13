from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Report, Student


async def get_by_id(db: AsyncSession, institution_id: int, report_id: int) -> Report | None:
    stmt = (
        select(Report)
        .join(Student, Student.id == Report.student_id)
        .where(Student.institution_id == institution_id, Report.id == report_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_latest_version(db: AsyncSession, student_id: int, academic_period_id: int) -> int:
    stmt = select(func.max(Report.version)).where(
        Report.student_id == student_id, Report.academic_period_id == academic_period_id
    )
    version = (await db.execute(stmt)).scalar_one_or_none()
    return version or 0


async def list_for_student(db: AsyncSession, student_id: int) -> list[Report]:
    stmt = (
        select(Report)
        .where(Report.student_id == student_id)
        .order_by(Report.academic_period_id.desc(), Report.version.desc())
    )
    return list((await db.execute(stmt)).scalars().all())
