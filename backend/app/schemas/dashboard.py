"""Esquemas Pydantic para dashboard (DTOs de salida)."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DashboardIndicator(BaseModel):
    name: str
    value: int | float
    trend: Optional[str] = None  # "up" | "down" | "stable"


class StudentsByGrade(BaseModel):
    grade: str
    count: int


class StudentsByCourse(BaseModel):
    course: str
    count: int


class DashboardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_students: int
    active_students: int
    withdrawn_students: int
    students_by_grade: list[StudentsByGrade]
    students_by_course: list[StudentsByCourse]
    total_enrollments: int
    pending_enrollments: int
    payments_this_month: int
    pending_charges: int
    overdue_charges: int
    cartera_outstanding: float
    upcoming_events: int
    recent_communications: int