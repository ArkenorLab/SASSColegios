from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import Conversation, Message


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class MessagePublic(BaseModel):
    id: int
    sender_id: int
    body: str
    sent_at: datetime

    @classmethod
    def from_model(cls, obj: Message) -> "MessagePublic":
        return cls(id=obj.id, sender_id=obj.sender_id, body=obj.body, sent_at=obj.sent_at)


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
    participant_user_ids: list[int]
    unread_count: int

    @classmethod
    def from_model(cls, obj: Conversation, *, unread_count: int) -> "ConversationPublic":
        return cls(
            id=obj.id,
            participant_user_ids=[p.user_id for p in obj.participants],
            unread_count=unread_count,
        )


class ConversationPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class ConversationPage(BaseModel):
    items: list[ConversationPublic]
    meta: ConversationPageMeta
