import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import Conversation, User
from app.db.session import get_db
from app.repositories import messaging as messaging_repo
from app.schemas.messaging import (
    ConversationPage,
    ConversationPageMeta,
    ConversationPublic,
    MessageCreate,
    MessagePage,
    MessagePublic,
)
from app.services import messaging as messaging_service

router = APIRouter(prefix="/conversations", tags=["messaging"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("", response_model=ConversationPublic, status_code=status.HTTP_201_CREATED)
async def start_conversation_with_directors(
    request: Request,
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    if user.role.name != "PADRE":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Solo un acudiente puede iniciar una conversación con dirección.",
        )

    try:
        conversation = await messaging_service.get_or_create_conversation_for_padre(
            db, padre=user, ip_address=_client_ip(request)
        )
    except messaging_service.NoDirectorAvailableError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    unread = await messaging_repo.list_unread_message_ids(db, conversation.id, user.id)
    return ConversationPublic.from_model(conversation, unread_count=len(unread))


@router.get("", response_model=ConversationPage)
async def list_conversations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("messaging:read")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPage:
    # Un DIRECTOR ve todas las conversaciones de la institución (sección 4
    # del requerimiento: "con todos los padres"); un PADRE solo la suya.
    if user.role.name == "PADRE":
        conversations, total = await messaging_repo.list_for_padre(
            db, require_institution_id(user), user.id, page=page, page_size=page_size
        )
    else:
        conversations, total = await messaging_repo.list_all_for_institution(
            db, require_institution_id(user), page=page, page_size=page_size
        )

    items = []
    for conversation in conversations:
        unread = await messaging_repo.list_unread_message_ids(db, conversation.id, user.id)
        items.append(ConversationPublic.from_model(conversation, unread_count=len(unread)))

    pages = math.ceil(total / page_size) if total else 0
    return ConversationPage(
        items=items,
        meta=ConversationPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


async def _get_conversation_or_404(
    db: AsyncSession, user: User, conversation_id: int
) -> Conversation:
    conversation = await messaging_repo.get_by_id(db, require_institution_id(user), conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversación no encontrada.")

    # Un DIRECTOR puede ver/responder cualquier conversación de su
    # institución; un PADRE solo la suya (participante real, no solo "es
    # padre en general" — mismo principio anti-BOLA del resto del sistema).
    if user.role.name == "PADRE" and not await messaging_repo.is_participant(
        db, conversation_id, user.id
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversación no encontrada.")

    return conversation


@router.get("/{conversation_id}", response_model=ConversationPublic)
async def get_conversation(
    conversation_id: int,
    user: User = Depends(require_permission("messaging:read")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    conversation = await _get_conversation_or_404(db, user, conversation_id)
    unread = await messaging_repo.list_unread_message_ids(db, conversation.id, user.id)
    return ConversationPublic.from_model(conversation, unread_count=len(unread))


@router.get("/{conversation_id}/messages", response_model=MessagePage)
async def list_messages(
    conversation_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("messaging:read")),
    db: AsyncSession = Depends(get_db),
) -> MessagePage:
    await _get_conversation_or_404(db, user, conversation_id)

    messages, total = await messaging_repo.list_messages(
        db, conversation_id, page=page, page_size=page_size
    )
    return MessagePage(
        items=[MessagePublic.from_model(m) for m in messages],
        page=page,
        page_size=page_size,
        total=total,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.post(
    "/{conversation_id}/messages", response_model=MessagePublic, status_code=status.HTTP_201_CREATED
)
async def send_message(
    conversation_id: int,
    payload: MessageCreate,
    request: Request,
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> MessagePublic:
    conversation = await _get_conversation_or_404(db, user, conversation_id)

    message = await messaging_service.send_message(
        db,
        conversation=conversation,
        sender=user,
        body=payload.body,
        ip_address=_client_ip(request),
    )
    return MessagePublic.from_model(message)


@router.post("/{conversation_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_conversation_read(
    conversation_id: int,
    user: User = Depends(require_permission("messaging:read")),
    db: AsyncSession = Depends(get_db),
) -> None:
    await _get_conversation_or_404(db, user, conversation_id)
    await messaging_service.mark_conversation_read(
        db, conversation_id=conversation_id, user_id=user.id
    )
