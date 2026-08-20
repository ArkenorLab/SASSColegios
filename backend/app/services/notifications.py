import logging
from collections.abc import Iterable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Notification
from app.infrastructure.email import get_email_sender
from app.repositories import notifications as notifications_repo
from app.repositories import users as users_repo

logger = logging.getLogger(__name__)

# Tipos que además del feed interno intentan un correo (best-effort) — el
# resto (ej. futuros tipos de bajo valor) se queda solo en `INTERNAL`. Esto
# es la "arquitectura para email" que pide la sección 23 del requerimiento:
# un canal más, sin tocar el resto de `notify()`. WhatsApp/Push (mismo
# requerimiento, marcados "futuro") se agregarían acá el día que exista un
# `WhatsAppSender`/`PushSender`, nunca antes.
_EMAIL_SUBJECTS: dict[str, str] = {
    "NUEVO_MENSAJE": "Tienes un mensaje nuevo",
    "NUEVO_BOLETIN": "Nuevo boletín disponible",
    "MENSUALIDAD_GENERADA": "Nueva mensualidad generada",
    "MENSUALIDAD_VENCIDA": "Mensualidad vencida",
    "NUEVO_EVENTO": "Nuevo evento programado",
}


class NotificationNotFoundError(Exception):
    pass


async def notify(
    db: AsyncSession, *, user_id: int, type_: str, payload: dict[str, Any]
) -> Notification:
    notification = await notifications_repo.create(
        db, user_id=user_id, type_=type_, payload=payload
    )

    subject = _EMAIL_SUBJECTS.get(type_)
    if subject:
        user = await users_repo.get_by_id(db, user_id)
        if user is not None:
            try:
                await get_email_sender().send(
                    to=user.email, subject=subject, body=payload.get("summary", subject)
                )
            except Exception:
                # Igual que `ConsoleEmailSender` en dev: el correo es un
                # canal best-effort, nunca debe tumbar la transacción que
                # disparó la notificación (ej. registrar un pago).
                logger.exception(
                    "No se pudo enviar el correo de notificación %s a user_id=%s",
                    type_,
                    user_id,
                )

    return notification


async def notify_many(
    db: AsyncSession, *, user_ids: Iterable[int], type_: str, payload: dict[str, Any]
) -> None:
    ids = list(set(user_ids))
    if not ids:
        return

    await notifications_repo.create_many(db, user_ids=ids, type_=type_, payload=payload)

    subject = _EMAIL_SUBJECTS.get(type_)
    if subject:
        for email in await users_repo.list_emails_by_ids(db, ids):
            try:
                await get_email_sender().send(
                    to=email, subject=subject, body=payload.get("summary", subject)
                )
            except Exception:
                logger.exception(
                    "No se pudo enviar el correo de notificación %s a %s", type_, email
                )


async def list_notifications(
    db: AsyncSession, *, user_id: int, unread_only: bool, page: int, page_size: int
) -> tuple[list[Notification], int]:
    return await notifications_repo.list_for_user(
        db, user_id=user_id, unread_only=unread_only, page=page, page_size=page_size
    )


async def get_unread_count(db: AsyncSession, *, user_id: int) -> int:
    return await notifications_repo.count_unread(db, user_id=user_id)


async def mark_as_read(db: AsyncSession, *, user_id: int, notification_id: int) -> Notification:
    """No pasa por `record_audit_event` (marcar como leída no es una acción

    sensible que valga la pena auditar) — mismo motivo y mismo patrón que
    `messaging_service.mark_conversation_read`: confirma la transacción acá
    mismo, si no `get_db` la revertiría al cerrar la sesión.
    """
    notification = await notifications_repo.get_by_id(
        db, user_id=user_id, notification_id=notification_id
    )
    if notification is None:
        raise NotificationNotFoundError("Notificación no encontrada.")
    await notifications_repo.mark_read(db, notification=notification)
    await db.commit()
    return notification


async def mark_all_as_read(db: AsyncSession, *, user_id: int) -> int:
    updated = await notifications_repo.mark_all_read(db, user_id=user_id)
    await db.commit()
    return updated
