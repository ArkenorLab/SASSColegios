from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog, User


async def search(
    db: AsyncSession,
    institution_id: int,
    *,
    action: str | None,
    resource_type: str | None,
    page: int,
    page_size: int,
) -> tuple[list[tuple[AuditLog, str | None]], int]:
    """Devuelve pares `(AuditLog, email_del_actor)` — `AuditLog` no tiene una

    relación ORM a `User` (solo la columna `user_id`, ver el modelo) para no
    acoplar la tabla de auditoría a la de usuarios más de lo necesario; el
    email se trae con un LEFT JOIN en la misma consulta en vez de hacer N+1
    lookups por fila.

    El filtro de seguridad es directo sobre `AuditLog.institution_id`
    (Fase 25 — antes dependía de un JOIN a `User`, lo que filtraba
    cross-tenant cualquier fila sin actor; ver auditoría de seguridad). El
    `outerjoin` a `User` se queda solo para resolver el email a mostrar.
    """
    base = (
        select(AuditLog, User.email)
        .outerjoin(User, User.id == AuditLog.user_id)
        .where(AuditLog.institution_id == institution_id)
    )
    if action is not None:
        base = base.where(AuditLog.action == action)
    if resource_type is not None:
        base = base.where(AuditLog.resource_type == resource_type)

    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = base.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1]) for row in rows], total
