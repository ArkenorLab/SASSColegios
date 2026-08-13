import logging
from typing import Protocol

logger = logging.getLogger(__name__)


class EmailSender(Protocol):
    async def send(self, *, to: str, subject: str, body: str) -> None: ...


class ConsoleEmailSender:
    """Implementación de desarrollo: escribe el correo al log en vez de

    enviarlo de verdad. La Fase 12 (Notificaciones) la reemplaza por un
    proveedor real (SMTP/SES/etc.) sin tocar el código que la usa — ver
    `app.infrastructure` en ARCHITECTURE.md.
    """

    async def send(self, *, to: str, subject: str, body: str) -> None:
        logger.info("[DEV EMAIL] to=%s subject=%r body=%r", to, subject, body)


def get_email_sender() -> EmailSender:
    return ConsoleEmailSender()
