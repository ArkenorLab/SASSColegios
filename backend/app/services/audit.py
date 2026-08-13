from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import AuditLog


async def record_audit_event(
    db: AsyncSession,
    *,
    user_id: int | None,
    action: str,
    resource_type: str,
    resource_id: int | None,
    ip_address: str | None,
    result: AuditResult,
    extra: dict | None = None,
) -> None:
    """Registra una acción auditable y confirma la transacción.

    Se hace commit aquí a propósito: un evento de auditoría representa el
    desenlace final de la operación (incluye cualquier cambio pendiente en
    la misma sesión, ej. `failed_login_attempts`), y nunca debe perderse
    aunque el llamador decida más tarde hacer rollback de otra cosa.
    """
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            result=result,
            extra=extra,
            created_at=datetime.now(UTC),
        )
    )
    await db.commit()
