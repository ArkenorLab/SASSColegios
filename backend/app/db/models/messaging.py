from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Conversation(Base, TimestampMixin):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))

    participants: Mapped[list["ConversationParticipant"]] = relationship(
        back_populates="conversation"
    )
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation")


class ConversationParticipant(Base):
    __tablename__ = "conversation_participants"

    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), primary_key=True)
    # `unique=True` (Fase 27): solo el acudiente se guarda como participante
    # (ver `app.repositories.messaging.create_conversation`), y un acudiente
    # tiene como máximo una conversación — sin esto, dos requests casi
    # simultáneos a "iniciar conversación" (ej. el doble-montaje de efectos
    # de React StrictMode en dev, o dos pestañas en producción) podían ver
    # ambos "no existe todavía" antes de que ninguno confirmara su INSERT, y
    # terminaban creando dos conversaciones para el mismo padre — la
    # siguiente lectura de `get_conversation_for_padre` reventaba con
    # `MultipleResultsFound`, dejando su mensajería rota hasta una
    # intervención manual en la base de datos. Encontrado con un test E2E
    # real (Playwright) contra el stack en Docker, no en un test de backend.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True, unique=True)

    conversation: Mapped[Conversation] = relationship(back_populates="participants")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(Text)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
    reads: Mapped[list["MessageRead"]] = relationship(back_populates="message")


class MessageRead(Base):
    __tablename__ = "message_reads"

    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    message: Mapped[Message] = relationship(back_populates="reads")
