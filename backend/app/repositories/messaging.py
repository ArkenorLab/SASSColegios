from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.enums import DIRECTOR_CONVERSATION_KINDS, ConversationKind
from app.db.models import (
    Conversation,
    ConversationParticipant,
    Enrollment,
    Guardian,
    Message,
    MessageRead,
    Student,
    StudentGuardian,
    Subject,
    TeacherAssignment,
    User,
)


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


async def get_role_conversation(
    db: AsyncSession, institution_id: int, kind: ConversationKind, user_id: int
) -> Conversation | None:
    """Conversación "de rol" (`DIRECTOR_PADRE`/`DIRECTOR_DOCENTE`) de esta

    persona — hay como máximo una por `(kind, user_id)`, reutilizarla evita
    crear un hilo nuevo cada vez que vuelve a pedir "hablar con dirección".
    """
    stmt = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .options(selectinload(Conversation.participants))
        .where(
            Conversation.institution_id == institution_id,
            Conversation.kind == kind,
            ConversationParticipant.user_id == user_id,
            ConversationParticipant.counterpart_user_id.is_(None),
        )
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_role_conversation(
    db: AsyncSession, institution_id: int, kind: ConversationKind, user_id: int
) -> Conversation:
    """Solo `user_id` queda como `ConversationParticipant` registrado — el

    otro lado (Dirección) NO se guarda como participante fijo: cualquier
    DIRECTOR de la institución puede ver y responder (ver
    `app.services.messaging`), así uno que se une después también ve las
    conversaciones que ya existían.
    """
    conversation = Conversation(institution_id=institution_id, kind=kind)
    db.add(conversation)
    await db.flush()
    db.add(
        ConversationParticipant(
            conversation_id=conversation.id, user_id=user_id, kind=kind, counterpart_user_id=None
        )
    )
    await db.flush()
    return conversation


async def get_pair_conversation(
    db: AsyncSession, institution_id: int, kind: ConversationKind, user_a_id: int, user_b_id: int
) -> Conversation | None:
    """Conversación "de par" (`DOCENTE_PADRE`/`DOCENTE_ESTUDIANTE`) entre

    estas dos personas específicas — a diferencia de una "de rol", acá
    ambos lados son individuos concretos, nunca "cualquiera de un rol".
    """
    stmt = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .options(selectinload(Conversation.participants))
        .where(
            Conversation.institution_id == institution_id,
            Conversation.kind == kind,
            ConversationParticipant.user_id == user_a_id,
            ConversationParticipant.counterpart_user_id == user_b_id,
        )
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_pair_conversation(
    db: AsyncSession, institution_id: int, kind: ConversationKind, user_a_id: int, user_b_id: int
) -> Conversation:
    """Inserta DOS filas espejo — (A, contraparte=B) y (B, contraparte=A) —

    para que el índice único parcial `uq_conv_participants_pair_kind_user_
    counterpart` detecte una carrera sin importar cuál de los dos lados la
    disparó primero (ver docstring de `ConversationParticipant`).
    """
    conversation = Conversation(institution_id=institution_id, kind=kind)
    db.add(conversation)
    await db.flush()
    db.add_all(
        [
            ConversationParticipant(
                conversation_id=conversation.id,
                user_id=user_a_id,
                kind=kind,
                counterpart_user_id=user_b_id,
            ),
            ConversationParticipant(
                conversation_id=conversation.id,
                user_id=user_b_id,
                kind=kind,
                counterpart_user_id=user_a_id,
            ),
        ]
    )
    await db.flush()
    return conversation


async def list_all_for_institution(
    db: AsyncSession, institution_id: int, *, page: int, page_size: int
) -> tuple[list[Conversation], int]:
    """Vista de Dirección: solo conversaciones donde Dirección es parte

    (`DIRECTOR_PADRE`/`DIRECTOR_DOCENTE`) — nunca `DOCENTE_PADRE`/
    `DOCENTE_ESTUDIANTE` (Fase 41), esas son estrictamente entre esas dos
    personas, Dirección no las supervisa (la sección 22 del requerimiento
    no pide moderación cruzada, solo controlar quién habla con quién).
    """
    base = select(Conversation).where(
        Conversation.institution_id == institution_id,
        Conversation.kind.in_(DIRECTOR_CONVERSATION_KINDS),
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


async def list_for_user(
    db: AsyncSession,
    institution_id: int,
    user_id: int,
    *,
    kinds: list[ConversationKind] | None = None,
    page: int,
    page_size: int,
) -> tuple[list[Conversation], int]:
    """Todas las conversaciones donde `user_id` es participante — antes

    (Fase 27) esto era "la única conversación del padre"; con Docente↔Padre/
    Docente↔Estudiante (Fase 41) un mismo usuario puede tener varias
    (una con Dirección + una por cada contraparte contactada), de ahí que
    ahora sea una lista paginada real, no un `scalar_one_or_none`.
    """
    base = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .where(
            Conversation.institution_id == institution_id,
            ConversationParticipant.user_id == user_id,
        )
    )
    if kinds:
        base = base.where(Conversation.kind.in_(kinds))
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = (
        base.options(selectinload(Conversation.participants))
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total


async def list_contactable_teachers_for_guardian(
    db: AsyncSession, guardian_id: int
) -> list[tuple[int, str, str, str]]:
    """Docentes que dictan alguna materia a algún hijo de este acudiente —

    `(teacher_user_id, teacher_email, subject_name, student_full_name)`,
    la lista de con quién puede iniciar una conversación `DOCENTE_PADRE`.
    """
    stmt = (
        select(
            TeacherAssignment.teacher_user_id,
            User.email,
            Subject.name,
            Student.first_name,
            Student.last_name,
        )
        .join(User, User.id == TeacherAssignment.teacher_user_id)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .join(Enrollment, Enrollment.course_id == TeacherAssignment.course_id)
        .join(Student, Student.id == Enrollment.student_id)
        .join(StudentGuardian, StudentGuardian.student_id == Student.id)
        .where(StudentGuardian.guardian_id == guardian_id, Enrollment.deleted_at.is_(None))
        .distinct()
        .order_by(Student.first_name, Subject.name)
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1], row[2], f"{row[3]} {row[4]}") for row in rows]


async def list_contactable_teachers_for_student(
    db: AsyncSession, student_id: int
) -> list[tuple[int, str, str, str]]:
    """Igual que `list_contactable_teachers_for_guardian`, pero para el

    propio estudiante (Fase 38/41): sin el salto por `StudentGuardian`, el
    estudiante es dueño directo de su matrícula.
    """
    stmt = (
        select(
            TeacherAssignment.teacher_user_id,
            User.email,
            Subject.name,
            Student.first_name,
            Student.last_name,
        )
        .join(User, User.id == TeacherAssignment.teacher_user_id)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .join(Enrollment, Enrollment.course_id == TeacherAssignment.course_id)
        .join(Student, Student.id == Enrollment.student_id)
        .where(Enrollment.student_id == student_id, Enrollment.deleted_at.is_(None))
        .distinct()
        .order_by(Subject.name)
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1], row[2], f"{row[3]} {row[4]}") for row in rows]


async def list_contactable_guardians_for_teacher(
    db: AsyncSession, teacher_user_id: int
) -> list[tuple[int, str, str, str]]:
    """Acudientes con cuenta propia de algún estudiante matriculado en un

    curso que dicta este docente — `(guardian_user_id, guardian_email,
    student_full_name, subject_name)`, la lista de con quién puede
    iniciar una conversación `DOCENTE_PADRE`.
    """
    stmt = (
        select(Guardian.user_id, User.email, Student.first_name, Student.last_name, Subject.name)
        .join(StudentGuardian, StudentGuardian.guardian_id == Guardian.id)
        .join(Student, Student.id == StudentGuardian.student_id)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .join(TeacherAssignment, TeacherAssignment.course_id == Enrollment.course_id)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .join(User, User.id == Guardian.user_id)
        .where(
            TeacherAssignment.teacher_user_id == teacher_user_id,
            Enrollment.deleted_at.is_(None),
            Guardian.user_id.is_not(None),
        )
        .distinct()
        .order_by(Student.first_name, Subject.name)
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1], f"{row[2]} {row[3]}", row[4]) for row in rows]


async def list_contactable_students_for_teacher(
    db: AsyncSession, teacher_user_id: int
) -> list[tuple[int, str, str, str]]:
    """Estudiantes con cuenta propia (Fase 38) matriculados en un curso que

    dicta este docente — `(student_user_id, student_email,
    student_full_name, subject_name)`, la lista de con quién puede
    iniciar una conversación `DOCENTE_ESTUDIANTE`. Un estudiante sin
    cuenta propia (la mayoría, sobre todo en una guardería) simplemente no
    aparece: no hay a quién notificarle ni con quién loguearse a leer.
    """
    stmt = (
        select(Student.user_id, Student.email, Student.first_name, Student.last_name, Subject.name)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .join(TeacherAssignment, TeacherAssignment.course_id == Enrollment.course_id)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .where(
            TeacherAssignment.teacher_user_id == teacher_user_id,
            Enrollment.deleted_at.is_(None),
            Student.user_id.is_not(None),
        )
        .distinct()
        .order_by(Student.first_name, Subject.name)
    )
    rows = (await db.execute(stmt)).all()
    return [(row[0], row[1], f"{row[2]} {row[3]}", row[4]) for row in rows]


async def list_messages(
    db: AsyncSession, conversation_id: int, *, page: int, page_size: int
) -> tuple[list[Message], int]:
    base = select(Message).where(Message.conversation_id == conversation_id)

    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()

    stmt = base.order_by(Message.sent_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total


async def create_message(
    db: AsyncSession,
    *,
    conversation_id: int,
    sender_id: int,
    body: str | None,
    attachment_storage_key: str | None = None,
    attachment_filename: str | None = None,
) -> Message:
    message = Message(
        conversation_id=conversation_id,
        sender_id=sender_id,
        body=body,
        attachment_storage_key=attachment_storage_key,
        attachment_filename=attachment_filename,
        sent_at=datetime.now(UTC),
    )
    db.add(message)
    await db.flush()
    return message


async def get_message(db: AsyncSession, conversation_id: int, message_id: int) -> Message | None:
    stmt = select(Message).where(
        Message.conversation_id == conversation_id, Message.id == message_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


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
