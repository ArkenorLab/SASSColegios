"""Servicio de estructura académica: años, grados, cursos, períodos."""

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AcademicPeriod, AcademicYear, Course, Grade
from app.schemas.academic import (
    AcademicPeriodCreate,
    AcademicPeriodUpdate,
    AcademicYearCreate,
    AcademicYearUpdate,
    CourseCreate,
    CourseUpdate,
    GradeCreate,
    GradeUpdate,
)


class AcademicService:
    """Lógica de negocio de estructura académica."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ── AcademicYear ──
    async def create_year(self, data: AcademicYearCreate, institution_id: int) -> AcademicYear:
        year = AcademicYear(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(year)
        await self._db.commit()
        await self._db.refresh(year)
        return year

    async def list_years(self, institution_id: int) -> list[AcademicYear]:
        result = await self._db.execute(
            select(AcademicYear).where(
                AcademicYear.institution_id == institution_id,
                AcademicYear.deleted_at.is_(None),
            )
        )
        return result.scalars().all()

    async def get_year(self, year_id: int, institution_id: int) -> AcademicYear | None:
        result = await self._db.execute(
            select(AcademicYear).where(
                AcademicYear.id == year_id,
                AcademicYear.institution_id == institution_id,
                AcademicYear.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def update_year(
        self, year_id: int, institution_id: int, data: AcademicYearUpdate
    ) -> AcademicYear | None:
        year = await self.get_year(year_id, institution_id)
        if year is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(year, field, value)
        await self._db.commit()
        await self._db.refresh(year)
        return year

    async def delete_year(self, year_id: int, institution_id: int) -> bool:
        year = await self.get_year(year_id, institution_id)
        if year is None:
            return False
        year.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── Grade ──
    async def create_grade(self, data: GradeCreate, institution_id: int) -> Grade:
        grade = Grade(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(grade)
        await self._db.commit()
        await self._db.refresh(grade)
        return grade

    async def list_grades(self, institution_id: int) -> list[Grade]:
        result = await self._db.execute(
            select(Grade).where(
                Grade.institution_id == institution_id,
                Grade.deleted_at.is_(None),
            ).order_by(Grade.order)
        )
        return result.scalars().all()

    async def get_grade(self, grade_id: int, institution_id: int) -> Grade | None:
        result = await self._db.execute(
            select(Grade).where(
                Grade.id == grade_id,
                Grade.institution_id == institution_id,
                Grade.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def update_grade(
        self, grade_id: int, institution_id: int, data: GradeUpdate
    ) -> Grade | None:
        grade = await self.get_grade(grade_id, institution_id)
        if grade is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(grade, field, value)
        await self._db.commit()
        await self._db.refresh(grade)
        return grade

    async def delete_grade(self, grade_id: int, institution_id: int) -> bool:
        grade = await self.get_grade(grade_id, institution_id)
        if grade is None:
            return False
        grade.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── Course ──
    async def create_course(self, data: CourseCreate, institution_id: int) -> Course:
        course = Course(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(course)
        await self._db.commit()
        await self._db.refresh(course)
        return course

    async def list_courses(
        self, institution_id: int, grade_id: int | None = None, year_id: int | None = None
    ) -> list[Course]:
        query = select(Course).where(
            Course.institution_id == institution_id,
            Course.deleted_at.is_(None),
        )
        if grade_id:
            query = query.where(Course.grade_id == grade_id)
        if year_id:
            query = query.where(Course.academic_year_id == year_id)
        result = await self._db.execute(query)
        return result.scalars().all()

    async def get_course(self, course_id: int, institution_id: int) -> Course | None:
        result = await self._db.execute(
            select(Course).where(
                Course.id == course_id,
                Course.institution_id == institution_id,
                Course.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def update_course(
        self, course_id: int, institution_id: int, data: CourseUpdate
    ) -> Course | None:
        course = await self.get_course(course_id, institution_id)
        if course is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(course, field, value)
        await self._db.commit()
        await self._db.refresh(course)
        return course

    async def delete_course(self, course_id: int, institution_id: int) -> bool:
        course = await self.get_course(course_id, institution_id)
        if course is None:
            return False
        course.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── AcademicPeriod ──
    async def create_period(self, data: AcademicPeriodCreate, institution_id: int) -> AcademicPeriod:
        period = AcademicPeriod(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(period)
        await self._db.commit()
        await self._db.refresh(period)
        return period

    async def list_periods(
        self, institution_id: int, year_id: int | None = None
    ) -> list[AcademicPeriod]:
        query = select(AcademicPeriod).where(
            AcademicPeriod.institution_id == institution_id,
            AcademicPeriod.deleted_at.is_(None),
        )
        if year_id:
            query = query.where(AcademicPeriod.academic_year_id == year_id)
        query = query.order_by(AcademicPeriod.order)
        result = await self._db.execute(query)
        return result.scalars().all()

    async def get_period(
        self, period_id: int, institution_id: int
    ) -> AcademicPeriod | None:
        result = await self._db.execute(
            select(AcademicPeriod).where(
                AcademicPeriod.id == period_id,
                AcademicPeriod.institution_id == institution_id,
                AcademicPeriod.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def update_period(
        self,
        period_id: int,
        institution_id: int,
        data: AcademicPeriodUpdate,
    ) -> AcademicPeriod | None:
        period = await self.get_period(period_id, institution_id)
        if period is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(period, field, value)
        await self._db.commit()
        await self._db.refresh(period)
        return period

    async def delete_period(self, period_id: int, institution_id: int) -> bool:
        period = await self.get_period(period_id, institution_id)
        if period is None:
            return False
        period.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True