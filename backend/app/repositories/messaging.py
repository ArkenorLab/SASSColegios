from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Conversation, ConversationParticipant, Message, MessageRead


async def get_by_id(
    db: AsyncSession, institution_id: int, conversation_id: int
) -> Conversation | None:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.participants))
        .where(Conversation.institution_id == institution_id, Conversation.id == conversation_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def is_participant(db: AsyncSession, conversation_id: int, user_id: int) -> bool:
    stmt = select(ConversationParticipant.user_id).where(
        ConversationParticipant.conversation_id == conversation_id,
        ConversationParticipant.user_id == user_id,
    )
    return (await db.execute(stmt)).first() is not None


async def get_conversation_for_padre(
    db: AsyncSession, institution_id: int, padre_user_id: int
) -> Conversation | None:
    """Mensajería "básica": un acudiente tiene como máximo una conversación

    con dirección — reutilizarla evita crear un hilo nuevo cada vez que
    vuelve a pedir "hablar con el director".
    """
    stmt = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .options(selectinload(Conversation.participants))
        .where(
            Conversation.institution_id == institution_id,
            ConversationParticipant.user_id == padre_user_id,
        )
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_conversation(
    db: AsyncSession, institution_id: int, padre_user_id: int
) -> Conversation:
    """Solo el acudiente queda como `ConversationParticipant` registrado.

    Los directores NO se guardan como participantes fijos: cualquier
    DIRECTOR de la institución puede ver y responder cualquier conversación
    (ver `app.services.messaging`) — así un director que se une después
    también ve las conversaciones que ya existían, en vez de quedar
    excluido por no haber sido agregado en el momento de su creación.
    """
    conversation = Conversation(institution_id=institution_id)
    db.add(conversation)
    await db.flush()
    db.add(ConversationParticipant(conversation_id=conversation.id, user_id=padre_user_id))
    await db.flush()
    return conversation


async def list_all_for_institution(
    db: AsyncSession, institution_id: int, *, page: int, page_size: int
) -> tuple[list[Conversation], int]:
    base = select(Conversation).where(Conversation.institution_id == institution_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = (
        base.options(selectinload(Conversation.participants))
        # Desempate por `id`: dos conversaciones creadas en la misma
        # transacción comparten el `now()` de Postgres (ver el mismo
        # motivo en `app.repositories.gallery.list_for_institution`).
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total


async def list_for_padre(
    db: AsyncSession, institution_id: int, padre_user_id: int, *, page: int, page_size: int
) -> tuple[list[Conversation], int]:
    base = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .where(
            Conversation.institution_id == institution_id,
            ConversationParticipant.user_id == padre_user_id,
        )
    )
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = (
        base.options(selectinload(Conversation.participants))
        # Desempate por `id`: dos conversaciones creadas en la misma
        # transacción comparten el `now()` de Postgres (ver el mismo
        # motivo en `app.repositories.gallery.list_for_institution`).
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total


async def list_messages(
    db: AsyncSession, conversation_id: int, *, page: int, page_size: int
) -> tuple[list[Message], int]:
    base = select(Message).where(Message.conversation_id == conversation_id)

    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = base.order_by(Message.sent_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total


async def create_message(
    db: AsyncSession, *, conversation_id: int, sender_id: int, body: str
) -> Message:
    message = Message(
        conversation_id=conversation_id,
        sender_id=sender_id,
        body=body,
        sent_at=datetime.now(UTC),
    )
    db.add(message)
    await db.flush()
    return message


async def list_unread_message_ids(
    db: AsyncSession, conversation_id: int, user_id: int
) -> list[int]:
    stmt = (
        select(Message.id)
        .outerjoin(
            MessageRead,
            (MessageRead.message_id == Message.id) & (MessageRead.user_id == user_id),
        )
        .where(Message.conversation_id == conversation_id, MessageRead.message_id.is_(None))
    )
    return [row[0] for row in (await db.execute(stmt)).all()]


async def mark_messages_read(db: AsyncSession, message_ids: list[int], user_id: int) -> None:
    if not message_ids:
        return
    now = datetime.now(UTC)
    for message_id in message_ids:
        db.add(MessageRead(message_id=message_id, user_id=user_id, read_at=now))
    await db.flush()
