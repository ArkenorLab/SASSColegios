import secrets

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import DIRECTOR_CONVERSATION_KINDS, AuditResult, ConversationKind
from app.db.models import Conversation, Message, User
from app.infrastructure.storage import get_file_storage
from app.repositories import enrollments as enrollments_repo
from app.repositories import grading as grading_repo
from app.repositories import guardians as guardians_repo
from app.repositories import messaging as messaging_repo
from app.repositories import students as students_repo
from app.repositories import users as users_repo
from app.services import notifications as notifications_service
from app.services.audit import record_audit_event


class MessagingServiceError(Exception):
    pass


class NoDirectorAvailableError(MessagingServiceError):
    pass


class EmptyMessageError(MessagingServiceError):
    pass


class NotAllowedToContactError(MessagingServiceError):
    """Se intentó iniciar una conversación `DOCENTE_PADRE`/`DOCENTE_

    ESTUDIANTE` entre dos personas que no comparten ningún curso — la
    sección 22 del requerimiento pide controlar estrictamente quién puede
    comunicarse con quién, esto es esa primitiva anti-IDOR.
    """


async def get_or_create_role_conversation(
    db: AsyncSession, *, user: User, kind: ConversationKind, ip_address: str | None
) -> Conversation:
    """Conversación "de rol" con Dirección — generaliza

    `get_or_create_conversation_for_padre` (Fase 27) a cualquier lado que
    hable con Dirección: un Acudiente (`DIRECTOR_PADRE`) o, desde la Fase
    41, un Docente (`DIRECTOR_DOCENTE`). Mismo mecanismo en los dos casos:
    Dirección nunca es un participante guardado, cualquier DIRECTOR de la
    institución responde. Idempotente: si `user` ya tiene una conversación
    de este `kind`, la reutiliza.
    """
    institution_id = require_institution_id(user)
    director_ids = await users_repo.list_ids_by_role_name(db, institution_id, "DIRECTOR")
    if not director_ids:
        raise NoDirectorAvailableError(
            "La institución no tiene ningún usuario DIRECTOR configurado todavía."
        )

    existing = await messaging_repo.get_role_conversation(db, institution_id, kind, user.id)
    if existing is not None:
        return existing

    try:
        conversation = await messaging_repo.create_role_conversation(
            db, institution_id, kind, user.id
        )
    except IntegrityError:
        # Carrera real entre el SELECT de arriba y este INSERT (Fase 27):
        # otra request concurrente para la misma persona ganó y ya
        # confirmó su propia conversación de este `kind` — el índice único
        # parcial `uq_conv_participants_role_kind_user` es justamente para
        # que la base de datos, nunca la app, tenga la última palabra. Se
        # descarta este intento (nunca se confirmó, el rollback no pierde
        # nada de este request) y se reutiliza la que ganó la carrera.
        await db.rollback()
        winner = await messaging_repo.get_role_conversation(db, institution_id, kind, user.id)
        assert winner is not None, "El IntegrityError solo ocurre si ya hay una fila ganadora."
        return winner

    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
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


async def get_or_create_conversation_for_padre(
    db: AsyncSession, *, padre: User, ip_address: str | None
) -> Conversation:
    """Compatibilidad hacia atrás del nombre de la Fase 27 — sigue siendo

    el único llamador real (`app.api.v1.messaging`), pero ahora delega a
    la versión genérica.
    """
    return await get_or_create_role_conversation(
        db, user=padre, kind=ConversationKind.DIRECTOR_PADRE, ip_address=ip_address
    )


async def _teacher_and_guardian_share_a_course(
    db: AsyncSession, *, teacher_user_id: int, guardian_id: int
) -> bool:
    teacher_course_ids = {
        a.course_id for a in await grading_repo.list_assignments_for_teacher(db, teacher_user_id)
    }
    if not teacher_course_ids:
        return False
    guardian_course_ids = await enrollments_repo.list_course_ids_for_guardian(db, guardian_id)
    return bool(teacher_course_ids & guardian_course_ids)


async def _teacher_and_student_share_a_course(
    db: AsyncSession, *, teacher_user_id: int, student_id: int
) -> bool:
    teacher_course_ids = {
        a.course_id for a in await grading_repo.list_assignments_for_teacher(db, teacher_user_id)
    }
    if not teacher_course_ids:
        return False
    student_course_ids = await enrollments_repo.list_course_ids_for_student(db, student_id)
    return bool(teacher_course_ids & student_course_ids)


async def _get_or_create_pair_conversation(
    db: AsyncSession,
    *,
    institution_id: int,
    kind: ConversationKind,
    user_a_id: int,
    user_b_id: int,
    ip_address: str | None,
) -> Conversation:
    existing = await messaging_repo.get_pair_conversation(
        db, institution_id, kind, user_a_id, user_b_id
    )
    if existing is not None:
        return existing

    try:
        conversation = await messaging_repo.create_pair_conversation(
            db, institution_id, kind, user_a_id, user_b_id
        )
    except IntegrityError:
        # Misma carrera que `get_or_create_role_conversation`, detectada
        # acá por `uq_conv_participants_pair_kind_user_counterpart` en vez
        # de `uq_conv_participants_role_kind_user` — ver el docstring de
        # `ConversationParticipant` para por qué una sola dirección del
        # índice alcanza sin importar quién disparó la carrera primero.
        await db.rollback()
        winner = await messaging_repo.get_pair_conversation(
            db, institution_id, kind, user_a_id, user_b_id
        )
        assert winner is not None, "El IntegrityError solo ocurre si ya hay una fila ganadora."
        return winner

    await record_audit_event(
        db,
        user_id=user_a_id,
        institution_id=institution_id,
        action="conversation_started",
        resource_type="conversation",
        resource_id=conversation.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    conversation_with_participants = await messaging_repo.get_by_id(
        db, institution_id, conversation.id
    )
    assert conversation_with_participants is not None
    return conversation_with_participants


async def get_or_create_teacher_guardian_conversation(
    db: AsyncSession, *, docente: User, guardian_user_id: int, ip_address: str | None
) -> Conversation:
    """Iniciada desde el lado del Docente (ej. desde el listado de un curso

    suyo). Solo permitido si el docente dicta alguna materia a algún hijo
    de este acudiente — nunca "cualquier acudiente de la institución".
    """
    institution_id = require_institution_id(docente)
    guardian = await guardians_repo.get_by_user_id(db, guardian_user_id)
    if guardian is None or not await _teacher_and_guardian_share_a_course(
        db, teacher_user_id=docente.id, guardian_id=guardian.id
    ):
        raise NotAllowedToContactError(
            "Solo puedes escribirle a un acudiente de un estudiante que tengas "
            "en alguno de tus cursos."
        )

    return await _get_or_create_pair_conversation(
        db,
        institution_id=institution_id,
        kind=ConversationKind.DOCENTE_PADRE,
        user_a_id=docente.id,
        user_b_id=guardian_user_id,
        ip_address=ip_address,
    )


async def get_or_create_guardian_teacher_conversation(
    db: AsyncSession, *, guardian: User, teacher_user_id: int, ip_address: str | None
) -> Conversation:
    """Mismo par que `get_or_create_teacher_guardian_conversation`, iniciado

    desde el lado del Acudiente (ej. desde la ficha de su hijo) — la
    validación de relación es simétrica.
    """
    institution_id = require_institution_id(guardian)
    guardian_record = await guardians_repo.get_by_user_id(db, guardian.id)
    if guardian_record is None or not await _teacher_and_guardian_share_a_course(
        db, teacher_user_id=teacher_user_id, guardian_id=guardian_record.id
    ):
        raise NotAllowedToContactError(
            "Solo puedes escribirle a un docente que le dicte una materia a alguno de tus hijos."
        )

    return await _get_or_create_pair_conversation(
        db,
        institution_id=institution_id,
        kind=ConversationKind.DOCENTE_PADRE,
        user_a_id=teacher_user_id,
        user_b_id=guardian.id,
        ip_address=ip_address,
    )


async def get_or_create_teacher_student_conversation(
    db: AsyncSession, *, docente: User, student_user_id: int, ip_address: str | None
) -> Conversation:
    """Iniciada desde el lado del Docente. Solo permitido si el docente

    dicta alguna materia en un curso donde este estudiante está
    matriculado — y el estudiante tiene que tener cuenta propia (Fase 38),
    si no no hay con quién conversar del otro lado.
    """
    institution_id = require_institution_id(docente)
    student = await students_repo.get_by_user_id(db, student_user_id)
    if student is None or not await _teacher_and_student_share_a_course(
        db, teacher_user_id=docente.id, student_id=student.id
    ):
        raise NotAllowedToContactError(
            "Solo puedes escribirle a un estudiante que tengas en alguno de tus cursos."
        )

    return await _get_or_create_pair_conversation(
        db,
        institution_id=institution_id,
        kind=ConversationKind.DOCENTE_ESTUDIANTE,
        user_a_id=docente.id,
        user_b_id=student_user_id,
        ip_address=ip_address,
    )


async def get_or_create_student_teacher_conversation(
    db: AsyncSession, *, estudiante: User, teacher_user_id: int, ip_address: str | None
) -> Conversation:
    """Mismo par que `get_or_create_teacher_student_conversation`, iniciado

    desde el lado del propio Estudiante.
    """
    institution_id = require_institution_id(estudiante)
    student_record = await students_repo.get_by_user_id(db, estudiante.id)
    if student_record is None or not await _teacher_and_student_share_a_course(
        db, teacher_user_id=teacher_user_id, student_id=student_record.id
    ):
        raise NotAllowedToContactError(
            "Solo puedes escribirle a un docente que te dicte una materia."
        )

    return await _get_or_create_pair_conversation(
        db,
        institution_id=institution_id,
        kind=ConversationKind.DOCENTE_ESTUDIANTE,
        user_a_id=teacher_user_id,
        user_b_id=estudiante.id,
        ip_address=ip_address,
    )


async def send_message(
    db: AsyncSession,
    *,
    conversation: Conversation,
    sender: User,
    body: str | None,
    attachment_content: bytes | None = None,
    attachment_filename: str | None = None,
    ip_address: str | None,
) -> Message:
    """`attachment_content` ya viene validado (tamaño/firma real del

    archivo) por el llamador — mismo reparto de responsabilidades que
    `reports_service.upload_report` (Fase 42, sección 22 del
    requerimiento: "Archivos", nunca implementado hasta ahora ni para
    Director↔Padre).
    """
    if not body and attachment_content is None:
        raise EmptyMessageError("Un mensaje necesita texto, un archivo adjunto, o los dos.")

    attachment_storage_key = None
    if attachment_content is not None:
        # Key opaca (nunca el nombre real del archivo, ver el modelo
        # `Message`) — mismo patrón que `institutions_service.upload_logo`.
        attachment_storage_key = f"messages/{conversation.id}/{secrets.token_hex(16)}"
        await get_file_storage().save(key=attachment_storage_key, content=attachment_content)

    message = await messaging_repo.create_message(
        db,
        conversation_id=conversation.id,
        sender_id=sender.id,
        body=body,
        attachment_storage_key=attachment_storage_key,
        attachment_filename=attachment_filename if attachment_storage_key else None,
    )

    # A quién avisar (Fase 39, generalizado en la 41): en un kind "de rol"
    # (`DIRECTOR_PADRE`/`DIRECTOR_DOCENTE`) Dirección nunca queda guardada
    # como participante (ver `create_role_conversation`) — si escribió el
    # otro lado, el destinatario es "cualquier DIRECTOR de la institución";
    # si escribió Dirección, o si es un kind "de par" (ambos lados sí están
    # guardados), el destinatario es el resto de los participantes.
    institution_id = require_institution_id(sender)
    if conversation.kind in DIRECTOR_CONVERSATION_KINDS and sender.role.name != "DIRECTOR":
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
