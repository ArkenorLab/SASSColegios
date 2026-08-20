from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import Report, Student, User
from app.infrastructure.storage import get_file_storage
from app.repositories import guardians as guardians_repo
from app.repositories import reports as reports_repo
from app.services import notifications as notifications_service
from app.services.audit import record_audit_event


async def upload_report(
    db: AsyncSession,
    *,
    student: Student,
    academic_year_id: int,
    academic_period_id: int,
    content: bytes,
    actor: User,
    ip_address: str | None,
) -> Report:
    """Sube un boletín nuevo. Nunca sobreescribe uno existente: si ya hay un

    boletín para ese estudiante+periodo, este queda como una versión nueva y
    el anterior se conserva íntegro en el historial (sección 20 del
    requerimiento).
    """
    next_version = await reports_repo.get_latest_version(db, student.id, academic_period_id) + 1

    key = f"reports/{student.institution_id}/{student.id}/{academic_period_id}/v{next_version}"
    await get_file_storage().save(key=key, content=content)

    report = Report(
        student_id=student.id,
        academic_year_id=academic_year_id,
        academic_period_id=academic_period_id,
        file_url=key,
        version=next_version,
        uploaded_by_user_id=actor.id,
        uploaded_at=datetime.now(UTC),
    )
    db.add(report)
    await db.flush()

    guardian_user_ids = await guardians_repo.list_user_ids_for_student(db, student.id)
    await notifications_service.notify_many(
        db,
        user_ids=guardian_user_ids,
        type_="NUEVO_BOLETIN",
        payload={
            "report_id": report.id,
            "student_id": student.id,
            "summary": (
                f"Hay un nuevo boletín disponible para {student.first_name} "
                f"{student.last_name}."
            ),
        },
    )

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="report_uploaded",
        resource_type="report",
        resource_id=report.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"student_id": student.id, "version": next_version},
    )
    return report
