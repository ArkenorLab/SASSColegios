from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import StudentGuardian


async def get_link(db: AsyncSession, student_id: int, guardian_id: int) -> StudentGuardian | None:
    stmt = select(StudentGuardian).where(
        StudentGuardian.student_id == student_id, StudentGuardian.guardian_id == guardian_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_for_student(db: AsyncSession, student_id: int) -> list[StudentGuardian]:
    stmt = (
        select(StudentGuardian)
        .options(selectinload(StudentGuardian.guardian))
        .where(StudentGuardian.student_id == student_id)
    )
    return list((await db.execute(stmt)).scalars().all())


async def list_for_guardian(db: AsyncSession, guardian_id: int) -> list[StudentGuardian]:
    stmt = select(StudentGuardian).where(StudentGuardian.guardian_id == guardian_id)
    return list((await db.execute(stmt)).scalars().all())
