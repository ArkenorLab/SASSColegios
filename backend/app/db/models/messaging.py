from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import ConversationKind
from app.db.mixins import TimestampMixin


class Conversation(Base, TimestampMixin):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    # Fase 41 (mensajería más allá de Director↔Padre) — default server-side
    # para el backfill de filas viejas, todas Director↔Padre en su momento.
    kind: Mapped[ConversationKind] = mapped_column(
        Enum(ConversationKind, native_enum=False, length=32, create_constraint=True),
        default=ConversationKind.DIRECTOR_PADRE,
    )

    participants: Mapped[list["ConversationParticipant"]] = relationship(
        back_populates="conversation"
    )
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation")


class ConversationParticipant(Base):
    """`kind`/`counterpart_user_id` (Fase 41) reemplazan el viejo `unique=True`

    global sobre `user_id` (Fase 27) — ese constraint asumía que un usuario
    tenía como máximo UNA conversación en todo el sistema, cierto mientras
    solo existía Director↔Padre. Con Docente↔Padre/Docente↔Estudiante un
    mismo Padre puede tener varias (una con Dirección, una por cada
    Docente contactado), así que la unicidad ahora es más fina:

    * Conversaciones "de rol" (`DIRECTOR_PADRE`/`DIRECTOR_DOCENTE`):
      `counterpart_user_id` siempre `NULL` — el otro lado es "cualquier
      DIRECTOR", no una persona guardada. Único índice parcial por
      `(kind, user_id)` cuando `counterpart_user_id IS NULL`: sigue
      habiendo como máximo una conversación de ese tipo por persona,
      mismo blindaje anti-carrera que antes.
    * Conversaciones "de par" (`DOCENTE_PADRE`/`DOCENTE_ESTUDIANTE`): CADA
      conversación inserta DOS filas espejo — (Docente, contraparte=Padre)
      y (Padre, contraparte=Docente) — así que un único índice parcial por
      `(kind, user_id, counterpart_user_id)` cuando `counterpart_user_id
      IS NOT NULL` detecta la carrera sin importar cuál de las dos
      direcciones la disparó primero.
    """

    __tablename__ = "conversation_participants"
    __table_args__ = (
        Index(
            "uq_conv_participants_role_kind_user",
            "kind",
            "user_id",
            unique=True,
            postgresql_where="counterpart_user_id IS NULL",
        ),
        Index(
            "uq_conv_participants_pair_kind_user_counterpart",
            "kind",
            "user_id",
            "counterpart_user_id",
            unique=True,
            postgresql_where="counterpart_user_id IS NOT NULL",
        ),
    )

    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    kind: Mapped[ConversationKind] = mapped_column(
        Enum(ConversationKind, native_enum=False, length=32, create_constraint=True),
        default=ConversationKind.DIRECTOR_PADRE,
    )
    counterpart_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)

    conversation: Mapped[Conversation] = relationship(back_populates="participants")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    # Nullable desde la Fase 42 (adjuntos): un mensaje puede ser solo un
    # archivo, sin texto — `app.services.messaging.send_message` exige que
    # al menos uno de los dos (`body`/adjunto) esté presente.
    body: Mapped[str | None] = mapped_column(Text, default=None)
    attachment_storage_key: Mapped[str | None] = mapped_column(String(300), default=None)
    # Nombre original del archivo, solo para mostrarlo en el hilo — la key
    # de storage ya es opaca (`secrets.token_hex`, ver
    # `app.services.messaging.send_message`), nunca el nombre real.
    attachment_filename: Mapped[str | None] = mapped_column(String(255), default=None)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
    reads: Mapped[list["MessageRead"]] = relationship(back_populates="message")


class MessageRead(Base):
    __tablename__ = "message_reads"

    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    message: Mapped[Message] = relationship(back_populates="reads")
