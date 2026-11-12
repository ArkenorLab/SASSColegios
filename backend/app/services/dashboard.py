"""Servicio de dashboard: agrega indicadores clave para la dirección."""

from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    AcademicPeriod,
    Course,
    Enrollment,
    Grade,
    Student,
    TuitionCharge,
)


class DashboardService:
    """Lógica de negocio de indicadores del dashboard."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_dashboard(self, institution_id: int) -> dict:
        """Calcula todos los indicadores del dashboard para una institución."""

        # ── Estudiantes ──
        total_result = await self._db.execute(
            select(func.count(Student.id)).where(
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
            )
        )
        total_students = total_result.scalar() or 0

        active_result = await self._db.execute(
            select(func.count(Student.id)).where(
                Student.institution_id == institution_id,
                Student.status == "activo",
                Student.deleted_at.is_(None),
            )
        )
        active_students = active_result.scalar() or 0

        withdrawn_result = await self._db.execute(
            select(func.count(Student.id)).where(
                Student.institution_id == institution_id,
                Student.status.in_(["retirado", "graduado"]),
                Student.deleted_at.is_(None),
            )
        )
        withdrawn_students = withdrawn_result.scalar() or 0

        # ── Estudiantes por grado ──
        by_grade_result = await self._db.execute(
            select(Grade.name, func.count(Student.id))
            .join(Enrollment, Enrollment.student_id == Student.id)
            .join(Grade, Enrollment.grade_id == Grade.id)
            .where(
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
                Grade.institution_id == institution_id,
                Grade.deleted_at.is_(None),
                Enrollment.deleted_at.is_(None),
            )
            .group_by(Grade.name)
        )
        students_by_grade = [
            {"grade": name, "count": count}
            for name, count in by_grade_result.all()
        ]

        # ── Estudiantes por curso ──
        by_course_result = await self._db.execute(
            select(Course.name, func.count(Student.id))
            .join(Enrollment, Enrollment.student_id == Student.id)
            .join(Course, Enrollment.course_id == Course.id)
            .where(
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
                Course.institution_id == institution_id,
                Course.deleted_at.is_(None),
                Enrollment.deleted_at.is_(None),
            )
            .group_by(Course.name)
        )
        students_by_course = [
            {"course": name, "count": count}
            for name, count in by_course_result.all()
        ]

        # ── Matrículas ──
        total_enr_result = await self._db.execute(
            select(func.count(Enrollment.id)).where(
                Enrollment.institution_id == institution_id,
                Enrollment.deleted_at.is_(None),
            )
        )
        total_enrollments = total_enr_result.scalar() or 0

        pending_enr_result = await self._db.execute(
            select(func.count(Enrollment.id)).where(
                Enrollment.institution_id == institution_id,
                Enrollment.status == "pendiente",
                Enrollment.deleted_at.is_(None),
            )
        )
        pending_enrollments = pending_enr_result.scalar() or 0

        # ── Pagos y cartera ──
        today = date.today()
        first_of_month = date(today.year, today.month, 1)

        payments_month_result = await self._db.execute(
            select(func.count(TuitionCharge.id)).join(
                TuitionCharge, TuitionCharge.id == TuitionCharge.id  # self-join placeholder
            ).where(
                TuitionCharge.institution_id == institution_id,
                TuitionCharge.status == "pagada",
                TuitionCharge.deleted_at.is_(None),
                TuitionCharge.generated_date >= first_of_month,
            )
        )
        # Simplificado: contar charges pagadas este mes
        payments_this_month = payments_month_result.scalar() or 0

        pending_charges_result = await self._db.execute(
            select(func.count(TuitionCharge.id)).where(
                TuitionCharge.institution_id == institution_id,
                TuitionCharge.status == "pendiente",
                TuitionCharge.deleted_at.is_(None),
            )
        )
        pending_charges = pending_charges_result.scalar() or 0

        overdue_charges_result = await self._db.execute(
            select(func.count(TuitionCharge.id)).where(
                TuitionCharge.institution_id == institution_id,
                TuitionCharge.status == "vencida",
                TuitionCharge.deleted_at.is_(None),
            )
        )
        overdue_charges = overdue_charges_result.scalar() or 0

        # Cartera pendiente (suma de montos no pagados)
        outstanding_result = await self._db.execute(
            select(func.coalesce(func.sum(TuitionCharge.amount), 0)).where(
                TuitionCharge.institution_id == institution_id,
                TuitionCharge.status.in_(["pendiente", "vencida", "parcial"]),
                TuitionCharge.deleted_at.is_(None),
            )
        )
        cartera_outstanding = float(outstanding_result.scalar() or 0)

        # ── Eventos próximos ──
        # (Placeholder - se completa en Fase 12 con el módulo de eventos)
        upcoming_events = 0

        # ── Comunicaciones recientes ──
        # (Placeholder - se completa en Fase 12 con el módulo de mensajería)
        recent_communications = 0

        return {
            "total_students": total_students,
            "active_students": active_students,
            "withdrawn_students": withdrawn_students,
            "students_by_grade": students_by_grade,
            "students_by_course": students_by_course,
            "total_enrollments": total_enrollments,
            "pending_enrollments": pending_enrollments,
            "payments_this_month": payments_this_month,
            "pending_charges": pending_charges,
            "overdue_charges": overdue_charges,
            "cartera_outstanding": round(cartera_outstanding, 2),
            "upcoming_events": upcoming_events,
            "recent_communications": recent_communications,
        }