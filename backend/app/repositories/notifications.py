from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Notification


async def create(
    db: AsyncSession, *, user_id: int, type_: str, payload: dict[str, Any]
) -> Notification:
    notification = Notification(user_id=user_id, type=type_, payload=payload, status="SENT")
    db.add(notification)
    await db.flush()
    return notification


async def create_many(
    db: AsyncSession, *, user_ids: list[int], type_: str, payload: dict[str, Any]
) -> None:
    """Un solo INSERT para todos los destinatarios (Fase 39), no un flush por

    fila: el reparto de un evento/mensaje puede tocar a todo el padrado de
    la institución, y un `db.add`+`await db.flush()` por usuario dentro de
    un loop convierte una sola acción (enviar un mensaje) en cientos de
    round-trips a la base — visible de verdad en desarrollo, donde el
    "happy-face" sembrado acumula usuarios de meses de corridas de tests.
    """
    if not user_ids:
        return
    await db.execute(
        insert(Notification),
        [
            {"user_id": user_id, "type": type_, "payload": payload, "status": "SENT"}
            for user_id in user_ids
        ],
    )
    await db.flush()


async def get_by_id(db: AsyncSession, *, user_id: int, notification_id: int) -> Notification | None:
    stmt = select(Notification).where(
        Notification.id == notification_id, Notification.user_id == user_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_for_user(
    db: AsyncSession, *, user_id: int, unread_only: bool, page: int, page_size: int
) -> tuple[list[Notification], int]:
    stmt = select(Notification).where(Notification.user_id == user_id)
    if unread_only:
        stmt = stmt.where(Notification.read_at.is_(None))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = (
        stmt.order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return list(rows), total


async def count_unread(db: AsyncSession, *, user_id: int) -> int:
    stmt = select(func.count()).where(
        Notification.user_id == user_id, Notification.read_at.is_(None)
    )
    return (await db.execute(stmt)).scalar_one()


async def mark_read(db: AsyncSession, *, notification: Notification) -> None:
    if notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        await db.flush()


async def mark_all_read(db: AsyncSession, *, user_id: int) -> int:
    now = datetime.now(UTC)
    stmt = (
        update(Notification)
        .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        .values(read_at=now)
    )
    result = await db.execute(stmt)
    return result.rowcount or 0
