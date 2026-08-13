from decimal import Decimal

from pydantic import BaseModel

from app.db.enums import EnrollmentStatus, StudentStatus


class CarteraSummary(BaseModel):
    total_balance: Decimal
    total_overdue: Decimal
    overdue_count: int
    open_charges_count: int


class PaymentsThisMonthSummary(BaseModel):
    total: Decimal
    count: int


class DashboardSummary(BaseModel):
    academic_year: int | None
    students_by_status: dict[StudentStatus, int]
    total_active_students: int
    enrollments_by_status: dict[EnrollmentStatus, int]
    cartera: CarteraSummary
    payments_this_month: PaymentsThisMonthSummary
