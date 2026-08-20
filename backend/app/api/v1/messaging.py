import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.enums import DIRECTOR_CONVERSATION_KINDS, ConversationKind
from app.db.models import Conversation, User
from app.db.session import get_db
from app.repositories import guardians as guardians_repo
from app.repositories import messaging as messaging_repo
from app.repositories import students as students_repo
from app.repositories import users as users_repo
from app.schemas.messaging import (
    ConversationPage,
    ConversationPageMeta,
    ConversationPublic,
    MessageCreate,
    MessagePage,
    MessagePublic,
    MessagingContactPublic,
    MessagingContactsPublic,
    StartConversationWithGuardian,
    StartConversationWithStudent,
    StartConversationWithTeacher,
)
from app.services import messaging as messaging_service

router = APIRouter(prefix="/conversations", tags=["messaging"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


async def _counterpart_label(db: AsyncSession, *, conversation: Conversation, viewer: User) -> str:
    """Quién es "el otro lado" desde el punto de vista de `viewer` — un

    kind "de rol" nunca guarda a Dirección como participante (ver
    `ConversationParticipant`), así que si `viewer` no es Director el otro
    lado es literalmente "Dirección"; si sí lo es, el otro lado es el
    participante guardado. En un kind "de par" ambos lados están
    guardados, se busca la fila propia y se lee su `counterpart_user_id`.
    """
    if conversation.kind in DIRECTOR_CONVERSATION_KINDS and viewer.role.name != "DIRECTOR":
        return "Dirección"

    if conversation.kind in DIRECTOR_CONVERSATION_KINDS:
        other_id = next((p.user_id for p in conversation.participants), None)
    else:
        other_id = next(
            (p.counterpart_user_id for p in conversation.participants if p.user_id == viewer.id),
            None,
        )
    if other_id is None:
        return "—"
    other = await users_repo.get_by_id(db, other_id)
    return other.email if other is not None else "—"


async def _to_public(
    db: AsyncSession, conversation: Conversation, *, viewer: User
) -> ConversationPublic:
    unread = await messaging_repo.list_unread_message_ids(db, conversation.id, viewer.id)
    label = await _counterpart_label(db, conversation=conversation, viewer=viewer)
    return ConversationPublic.from_model(
        conversation, unread_count=len(unread), counterpart_label=label
    )


@router.post("", response_model=ConversationPublic, status_code=status.HTTP_201_CREATED)
async def start_conversation_with_directors(
    request: Request,
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    if user.role.name == "PADRE":
        kind = ConversationKind.DIRECTOR_PADRE
    elif user.role.name == "DOCENTE":
        kind = ConversationKind.DIRECTOR_DOCENTE
    else:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Solo un acudiente o un docente pueden iniciar una conversación con dirección.",
        )

    try:
        conversation = await messaging_service.get_or_create_role_conversation(
            db, user=user, kind=kind, ip_address=_client_ip(request)
        )
    except messaging_service.NoDirectorAvailableError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return await _to_public(db, conversation, viewer=user)


@router.post(
    "/with-teacher", response_model=ConversationPublic, status_code=status.HTTP_201_CREATED
)
async def start_conversation_with_teacher(
    payload: StartConversationWithTeacher,
    request: Request,
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    """Un Acudiente o un Estudiante inician conversación con un Docente

    concreto (Fase 41) — mismo endpoint para los dos roles, la validación
    de "comparten un curso" ya distingue el resto.
    """
    try:
        if user.role.name == "PADRE":
            conversation = await messaging_service.get_or_create_guardian_teacher_conversation(
                db,
                guardian=user,
                teacher_user_id=payload.teacher_user_id,
                ip_address=_client_ip(request),
            )
        elif user.role.name == "ESTUDIANTE":
            conversation = await messaging_service.get_or_create_student_teacher_conversation(
                db,
                estudiante=user,
                teacher_user_id=payload.teacher_user_id,
                ip_address=_client_ip(request),
            )
        else:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Solo un acudiente o un estudiante pueden escribirle a un docente.",
            )
    except messaging_service.NotAllowedToContactError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc

    return await _to_public(db, conversation, viewer=user)


@router.post(
    "/with-guardian", response_model=ConversationPublic, status_code=status.HTTP_201_CREATED
)
async def start_conversation_with_guardian(
    payload: StartConversationWithGuardian,
    request: Request,
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    if user.role.name != "DOCENTE":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Solo un docente puede escribirle a un acudiente."
        )

    try:
        conversation = await messaging_service.get_or_create_teacher_guardian_conversation(
            db,
            docente=user,
            guardian_user_id=payload.guardian_user_id,
            ip_address=_client_ip(request),
        )
    except messaging_service.NotAllowedToContactError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc

    return await _to_public(db, conversation, viewer=user)


@router.post(
    "/with-student", response_model=ConversationPublic, status_code=status.HTTP_201_CREATED
)
async def start_conversation_with_student(
    payload: StartConversationWithStudent,
    request: Request,
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    if user.role.name != "DOCENTE":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Solo un docente puede escribirle a un estudiante."
        )

    try:
        conversation = await messaging_service.get_or_create_teacher_student_conversation(
            db,
            docente=user,
            student_user_id=payload.student_user_id,
            ip_address=_client_ip(request),
        )
    except messaging_service.NotAllowedToContactError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc

    return await _to_public(db, conversation, viewer=user)


@router.get("/contacts", response_model=MessagingContactsPublic)
async def list_messaging_contacts(
    user: User = Depends(require_permission("messaging:write")),
    db: AsyncSession = Depends(get_db),
) -> MessagingContactsPublic:
    """Con quién puede el usuario actual iniciar una conversación TODAVÍA

    NO existente (Fase 41) — separado de `GET /conversations` (las que ya
    existen). La forma de la respuesta es la misma para todos los roles
    (listas vacías donde no aplique) para que el frontend no tenga que
    ramificar por rol al leerla.
    """
    if user.role.name == "PADRE":
        guardian = await guardians_repo.get_by_user_id(db, user.id)
        rows = (
            await messaging_repo.list_contactable_teachers_for_guardian(db, guardian.id)
            if guardian is not None
            else []
        )
        return MessagingContactsPublic(
            teachers=[
                MessagingContactPublic(
                    user_id=r[0], email=r[1], subject_name=r[2], student_name=r[3]
                )
                for r in rows
            ]
        )

    if user.role.name == "ESTUDIANTE":
        student = await students_repo.get_by_user_id(db, user.id)
        rows = (
            await messaging_repo.list_contactable_teachers_for_student(db, student.id)
            if student is not None
            else []
        )
        return MessagingContactsPublic(
            teachers=[
                MessagingContactPublic(
                    user_id=r[0], email=r[1], subject_name=r[2], student_name=r[3]
                )
                for r in rows
            ]
        )

    if user.role.name == "DOCENTE":
        guardian_rows = await messaging_repo.list_contactable_guardians_for_teacher(db, user.id)
        student_rows = await messaging_repo.list_contactable_students_for_teacher(db, user.id)
        return MessagingContactsPublic(
            guardians=[
                MessagingContactPublic(
                    user_id=r[0], email=r[1], student_name=r[2], subject_name=r[3]
                )
                for r in guardian_rows
            ],
            students=[
                MessagingContactPublic(
                    user_id=r[0], email=r[1], student_name=r[2], subject_name=r[3]
                )
                for r in student_rows
            ],
        )

    return MessagingContactsPublic()


@router.get("", response_model=ConversationPage)
async def list_conversations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("messaging:read")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPage:
    institution_id = require_institution_id(user)
    # Un DIRECTOR ve todas las conversaciones "de rol" de la institución
    # (con cualquier Acudiente o Docente); cada otro rol ve las suyas
    # propias, que ahora (Fase 41) pueden ser de más de un kind a la vez.
    if user.role.name == "DIRECTOR":
        conversations, total = await messaging_repo.list_all_for_institution(
            db, institution_id, page=page, page_size=page_size
        )
    elif user.role.name == "PADRE":
        conversations, total = await messaging_repo.list_for_user(
            db,
            institution_id,
            user.id,
            kinds=[ConversationKind.DIRECTOR_PADRE, ConversationKind.DOCENTE_PADRE],
            page=page,
            page_size=page_size,
        )
    elif user.role.name == "DOCENTE":
        conversations, total = await messaging_repo.list_for_user(
            db,
            institution_id,
            user.id,
            kinds=[
                ConversationKind.DIRECTOR_DOCENTE,
                ConversationKind.DOCENTE_PADRE,
                ConversationKind.DOCENTE_ESTUDIANTE,
            ],
            page=page,
            page_size=page_size,
        )
    else:  # ESTUDIANTE
        conversations, total = await messaging_repo.list_for_user(
            db,
            institution_id,
            user.id,
            kinds=[ConversationKind.DOCENTE_ESTUDIANTE],
            page=page,
            page_size=page_size,
        )

    items = [await _to_public(db, conversation, viewer=user) for conversation in conversations]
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

    # Un DIRECTOR puede ver/responder cualquier conversación "de rol" de su
    # institución (nunca las "de par" Docente↔Padre/Docente↔Estudiante,
    # que no supervisa — ver `list_all_for_institution`); cualquier otro
    # rol solo si es un participante real (mismo principio anti-BOLA del
    # resto del sistema: nunca "es de este rol en general").
    if user.role.name == "DIRECTOR":
        if conversation.kind not in DIRECTOR_CONVERSATION_KINDS:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversación no encontrada.")
    elif not await messaging_repo.is_participant(db, conversation_id, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversación no encontrada.")

    return conversation


@router.get("/{conversation_id}", response_model=ConversationPublic)
async def get_conversation(
    conversation_id: int,
    user: User = Depends(require_permission("messaging:read")),
    db: AsyncSession = Depends(get_db),
) -> ConversationPublic:
    conversation = await _get_conversation_or_404(db, user, conversation_id)
    return await _to_public(db, conversation, viewer=user)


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
