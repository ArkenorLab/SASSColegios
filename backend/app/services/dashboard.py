from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import EnrollmentStatus, StudentStatus, TuitionChargeStatus
from app.domain.billing import summarize_charge
from app.repositories import academic as academic_repo
from app.repositories import billing as billing_repo
from app.repositories import dashboard as dashboard_repo
from app.schemas.dashboard import CarteraSummary, DashboardSummary, PaymentsThisMonthSummary
from app.services.billing import get_grace_days

# Un estudiante "activo" para el indicador principal del dashboard es uno
# que hoy asiste (MATRICULADO/ACTIVO) — PREINSCRITO todavía no asiste,
# RETIRADO/GRADUADO/SUSPENDIDO ya no cuentan como matrícula vigente.
_ACTIVE_STUDENT_STATUSES = {StudentStatus.MATRICULADO, StudentStatus.ACTIVO}


def _month_bounds(today: date) -> tuple[date, date]:
    start = today.replace(day=1)
    if today.month == 12:
        end = today.replace(year=today.year + 1, month=1, day=1)
    else:
        end = today.replace(month=today.month + 1, day=1)

    return start, end - timedelta(days=1)


async def build_summary(db: AsyncSession, institution_id: int) -> DashboardSummary:
    students_by_status = await dashboard_repo.count_students_by_status(db, institution_id)
    total_active_students = sum(
        count for status, count in students_by_status.items() if status in _ACTIVE_STUDENT_STATUSES
    )

    current_year = await academic_repo.get_current_academic_year(db, institution_id)
    enrollments_by_status: dict[EnrollmentStatus, int] = {}
    if current_year is not None:
        enrollments_by_status = await dashboard_repo.count_enrollments_by_status(
            db, institution_id, current_year.id
        )

    grace_days = await get_grace_days(db, institution_id)
    open_charges = await billing_repo.list_all_open_charges(db, institution_id)
    total_balance = Decimal("0")
    total_overdue = Decimal("0")
    overdue_count = 0
    for charge in open_charges:
        summary = summarize_charge(charge, grace_days=grace_days)
        total_balance += summary.balance
        if summary.status == TuitionChargeStatus.VENCIDA:
            total_overdue += summary.balance
            overdue_count += 1

    start, end = _month_bounds(date.today())
    payments_total, payments_count = await dashboard_repo.sum_active_payments_between(
        db, institution_id, start, end
    )

    return DashboardSummary(
        academic_year=current_year.year if current_year is not None else None,
        students_by_status=students_by_status,
        total_active_students=total_active_students,
        enrollments_by_status=enrollments_by_status,
        cartera=CarteraSummary(
            total_balance=total_balance,
            total_overdue=total_overdue,
            overdue_count=overdue_count,
            open_charges_count=len(open_charges),
        ),
        payments_this_month=PaymentsThisMonthSummary(total=payments_total, count=payments_count),
    )
