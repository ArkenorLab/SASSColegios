from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import EnrollmentStatus, PaymentStatus, StudentStatus
from app.db.models import Enrollment, Payment, Student, TuitionCharge


async def count_students_by_status(
    db: AsyncSession, institution_id: int
) -> dict[StudentStatus, int]:
    stmt = (
        select(Student.status, func.count())
        .where(Student.institution_id == institution_id, Student.deleted_at.is_(None))
        .group_by(Student.status)
    )
    rows = (await db.execute(stmt)).all()
    return {status: count for status, count in rows}


async def count_enrollments_by_status(
    db: AsyncSession, institution_id: int, academic_year_id: int
) -> dict[EnrollmentStatus, int]:
    stmt = (
        select(Enrollment.status, func.count())
        .join(Student, Student.id == Enrollment.student_id)
        .where(
            Student.institution_id == institution_id,
            Enrollment.academic_year_id == academic_year_id,
            Enrollment.deleted_at.is_(None),
        )
        .group_by(Enrollment.status)
    )
    rows = (await db.execute(stmt)).all()
    return {status: count for status, count in rows}


async def sum_active_payments_between(
    db: AsyncSession, institution_id: int, start: date, end: date
) -> tuple[Decimal, int]:
    """Total y cantidad de pagos activos (no anulados) registrados entre

    `start` y `end` (ambos inclusive) — usado para "ingresos del mes" en el
    dashboard. Nunca cuenta pagos anulados: `refresh` de cartera ya deja esa
    responsabilidad al estado `PaymentStatus`, no hay que recalcularlo aquí.
    """
    stmt = (
        select(func.coalesce(func.sum(Payment.amount), 0), func.count())
        .join(TuitionCharge, TuitionCharge.id == Payment.charge_id)
        .join(Student, Student.id == TuitionCharge.student_id)
        .where(
            Student.institution_id == institution_id,
            Payment.status == PaymentStatus.ACTIVO,
            func.date(Payment.paid_at) >= start,
            func.date(Payment.paid_at) <= end,
        )
    )
    total, count = (await db.execute(stmt)).one()
    return Decimal(total), count
