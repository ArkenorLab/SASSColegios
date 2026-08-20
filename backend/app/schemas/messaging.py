from datetime import datetime

from pydantic import BaseModel, Field

from app.db.enums import ConversationKind
from app.db.models import Conversation, Message


class StartConversationWithTeacher(BaseModel):
    teacher_user_id: int


class StartConversationWithGuardian(BaseModel):
    guardian_user_id: int


class StartConversationWithStudent(BaseModel):
    student_user_id: int


class MessagingContactPublic(BaseModel):
    """Alguien con quien el usuario actual puede iniciar una conversación

    todavía no existente — distinto de `ConversationPublic` (una
    conversación ya creada). `user_id` es lo que se manda de vuelta a
    `POST /conversations/with-teacher|with-guardian|with-student`.
    """

    user_id: int
    email: str
    student_name: str
    subject_name: str


class MessagingContactsPublic(BaseModel):
    teachers: list[MessagingContactPublic] = Field(default_factory=list)
    guardians: list[MessagingContactPublic] = Field(default_factory=list)
    students: list[MessagingContactPublic] = Field(default_factory=list)


class MessagePublic(BaseModel):
    id: int
    sender_id: int
    body: str | None
    attachment_filename: str | None
    sent_at: datetime

    @classmethod
    def from_model(cls, obj: Message) -> "MessagePublic":
        return cls(
            id=obj.id,
            sender_id=obj.sender_id,
            body=obj.body,
            attachment_filename=obj.attachment_filename,
            sent_at=obj.sent_at,
        )


class MessageAttachmentDownloadResponse(BaseModel):
    url: str
    expires_in: int


class MessagePage(BaseModel):
    items: list[MessagePublic]
    page: int
    page_size: int
    total: int
    # Agregado en la Fase 36, junto con la paginación de conversaciones —
    # este endpoint ya paginaba desde antes, pero su respuesta nunca trajo
    # `pages` (a diferencia de todos los demás listados paginados del
    # sistema), así que el frontend no podía saber cuántas páginas había
    # sin recalcularlo él mismo.
    pages: int


class ConversationPublic(BaseModel):
    id: int
    kind: ConversationKind
    participant_user_ids: list[int]
    unread_count: int
    # Quién es "el otro lado" para quien está mirando (Fase 41): "Dirección"
    # en un kind de rol si quien mira no es Director, o el email real del
    # participante guardado en cualquier otro caso — resuelto por el
    # llamador (necesita una consulta a `User`, no vive en el modelo).
    counterpart_label: str

    @classmethod
    def from_model(
        cls, obj: Conversation, *, unread_count: int, counterpart_label: str
    ) -> "ConversationPublic":
        return cls(
            id=obj.id,
            kind=obj.kind,
            participant_user_ids=[p.user_id for p in obj.participants],
            unread_count=unread_count,
            counterpart_label=counterpart_label,
        )


class ConversationPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class ConversationPage(BaseModel):
    items: list[ConversationPublic]
    meta: ConversationPageMeta
