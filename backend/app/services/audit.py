from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import AuditLog


async def record_audit_event(
    db: AsyncSession,
    *,
    user_id: int | None,
    institution_id: int | None,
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

    `institution_id` es obligatorio (aunque pueda ser `None`) a propósito
    — Fase 25: antes de este cambio, el listado de auditoría dependía de
    un JOIN a `User` para filtrar por institución, y cualquier fila sin
    actor (`user_id IS NULL`) se filtraba a CUALQUIER institución que
    consultara. Que cada caller tenga que pensar explícitamente qué
    institución corresponde (o decidir conscientemente que no hay
    ninguna, ej. un login fallido con un correo que no existe) evita que
    se vuelva a colar un evento sin tenant por descuido.
    """
    db.add(
        AuditLog(
            user_id=user_id,
            institution_id=institution_id,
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
