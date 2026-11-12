"""Endpoints de mensajería: conversaciones y mensajes."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.schemas.phase12 import (
    ConversationCreate,
    ConversationResponse,
    MessageCreate,
    MessageResponse,
)
from app.services.phase12 import MessagingService

router = APIRouter(prefix="/conversations", tags=["messaging"])


def _get_service(db: DBSession) -> MessagingService:
    return MessagingService(db=db)


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    data: ConversationCreate,
    current_user: User = Depends(require_permission("messages:write")),
    db: DBSession = Depends(),
) -> ConversationResponse:
    service = _get_service(db)
    conv = await service.create_conversation(
        data, current_user.institution_id, current_user.id
    )
    return ConversationResponse.model_validate(conv)


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(
    current_user: User = Depends(require_permission("messages:read")),
    db: DBSession = Depends(),
) -> list[ConversationResponse]:
    service = _get_service(db)
    convs = await service.list_conversations(
        current_user.institution_id, current_user.id
    )
    return [ConversationResponse.model_validate(c) for c in convs]


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
async def list_messages(
    conversation_id: int,
    current_user: User = Depends(require_permission("messages:read")),
    db: DBSession = Depends(),
) -> list[MessageResponse]:
    service = _get_service(db)
    msgs = await service.list_messages(conversation_id)
    return [MessageResponse.model_validate(m) for m in msgs]


@router.post("/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    conversation_id: int,
    data: MessageCreate,
    current_user: User = Depends(require_permission("messages:write")),
    db: DBSession = Depends(),
) -> MessageResponse:
    data.conversation_id = conversation_id
    service = _get_service(db)
    msg = await service.send_message(data, current_user.id)
    return MessageResponse.model_validate(msg)