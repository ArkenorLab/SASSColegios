from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import AuditResult
from app.db.models import Conversation, Message, User
from app.repositories import messaging as messaging_repo
from app.repositories import users as users_repo
from app.services import notifications as notifications_service
from app.services.audit import record_audit_event


class MessagingServiceError(Exception):
    pass


class NoDirectorAvailableError(MessagingServiceError):
    pass


async def get_or_create_conversation_for_padre(
    db: AsyncSession, *, padre: User, ip_address: str | None
) -> Conversation:
    """Mensajería "básica" (sección 4 del requerimiento): un acudiente solo

    puede hablar con el equipo de dirección, nunca con otro acudiente.
    Cualquier usuario DIRECTOR de la institución puede ver y responder la
    conversación — no se guarda una lista fija de directores participantes
    (ver `app.repositories.messaging.create_conversation` para el porqué).
    Idempotente: si el acudiente ya tiene una conversación, la reutiliza.
    """
    institution_id = require_institution_id(padre)
    director_ids = await users_repo.list_ids_by_role_name(db, institution_id, "DIRECTOR")
    if not director_ids:
        raise NoDirectorAvailableError(
            "La institución no tiene ningún usuario DIRECTOR configurado todavía."
        )

    existing = await messaging_repo.get_conversation_for_padre(db, institution_id, padre.id)
    if existing is not None:
        return existing

    try:
        conversation = await messaging_repo.create_conversation(db, institution_id, padre.id)
    except IntegrityError:
        # Carrera real entre el SELECT de arriba y este INSERT (Fase 27):
        # otra request concurrente para el mismo padre ganó y ya confirmó
        # su propia conversación — `conversation_participants.user_id` es
        # UNIQUE justamente para que la base de datos, nunca la app, tenga
        # la última palabra. Se descarta este intento (nunca se confirmó,
        # el rollback no pierde nada de este request) y se reutiliza la que
        # ganó la carrera.
        await db.rollback()
        winner = await messaging_repo.get_conversation_for_padre(db, institution_id, padre.id)
        assert winner is not None, "El IntegrityError solo ocurre si ya hay una fila ganadora."
        return winner

    await record_audit_event(
        db,
        user_id=padre.id,
        institution_id=padre.institution_id,
        action="conversation_started",
        resource_type="conversation",
        resource_id=conversation.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    # Releer con `participants` precargado: ni leerlo ni asignarlo sobre el
    # objeto recién creado es seguro dentro de un `AsyncSession` (dispara un
    # lazy-load implícito → MissingGreenlet) — mismo patrón que
    # `events_service.create_event`/`gallery_service.create_album`.
    conversation_with_participants = await messaging_repo.get_by_id(
        db, institution_id, conversation.id
    )
    assert conversation_with_participants is not None
    return conversation_with_participants


async def send_message(
    db: AsyncSession, *, conversation: Conversation, sender: User, body: str, ip_address: str | None
) -> Message:
    message = await messaging_repo.create_message(
        db, conversation_id=conversation.id, sender_id=sender.id, body=body
    )

    # A quién avisar (Fase 39): un director nunca queda guardado como
    # participante fijo (ver `create_conversation`), así que si escribió un
    # acudiente el destinatario es "cualquier DIRECTOR de la institución",
    # y si escribió dirección el destinatario es el acudiente participante.
    institution_id = require_institution_id(sender)
    if sender.role.name == "PADRE":
        recipient_ids = await users_repo.list_ids_by_role_name(db, institution_id, "DIRECTOR")
    else:
        recipient_ids = [p.user_id for p in conversation.participants if p.user_id != sender.id]
    await notifications_service.notify_many(
        db,
        user_ids=recipient_ids,
        type_="NUEVO_MENSAJE",
        payload={"conversation_id": conversation.id, "summary": "Tienes un mensaje nuevo."},
    )

    await record_audit_event(
        db,
        user_id=sender.id,
        institution_id=sender.institution_id,
        action="message_sent",
        resource_type="conversation",
        resource_id=conversation.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return message


async def mark_conversation_read(db: AsyncSession, *, conversation_id: int, user_id: int) -> None:
    """No pasa por `record_audit_event` (marcar como leído no es una acción

    sensible que valga la pena auditar), así que confirma la transacción
    directamente — sin esto, `AsyncSessionLocal`/`get_db` haría rollback de
    los `MessageRead` al cerrar la sesión al final del request (mismo
    patrón que `billing_service.refresh_overdue_charges`).

    Dos requests casi simultáneos (mismo síntoma que
    `get_or_create_conversation_for_padre`, Fase 28: el doble-montaje de
    efectos de React StrictMode en dev, o dos pestañas en producción)
    pueden calcular el mismo conjunto de "no leídos" antes de que ninguno
    confirme su INSERT — el segundo choca contra la primary key compuesta
    de `MessageRead` (`message_id`, `user_id`), ya única por diseño. Se
    descarta ese intento en vez de propagar un 500: el otro request ya
    logró el mismo efecto (esos mensajes quedaron marcados como leídos), y
    si alguno quedó afuera de la carrera, la próxima vez que se abra la
    conversación se vuelve a intentar — es un recibo de lectura, no una
    garantía transaccional estricta.
    """
    unread_ids = await messaging_repo.list_unread_message_ids(db, conversation_id, user_id)
    try:
        await messaging_repo.mark_messages_read(db, unread_ids, user_id)
        await db.commit()
    except IntegrityError:
        await db.rollback()
