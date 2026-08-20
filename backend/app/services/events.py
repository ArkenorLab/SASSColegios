from typing import Any

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import AuditResult, EventStatus, EventVisibility
from app.db.models import Event, EventCourse, User
from app.domain.events import can_transition
from app.repositories import enrollments as enrollments_repo
from app.repositories import events as events_repo
from app.repositories import guardians as guardians_repo
from app.repositories import students as students_repo
from app.services.audit import record_audit_event


class EventServiceError(Exception):
    pass


class InvalidTransitionError(EventServiceError):
    pass


async def create_event(
    db: AsyncSession,
    *,
    institution_id: int,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> Event:
    course_ids = fields.pop("course_ids", [])
    event = Event(institution_id=institution_id, created_by_user_id=actor.id, **fields)
    db.add(event)
    await db.flush()

    for course_id in course_ids:
        db.add(EventCourse(event_id=event.id, course_id=course_id))
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="event_created",
        resource_type="event",
        resource_id=event.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    event_with_courses = await events_repo.get_by_id(db, institution_id, event.id)
    assert event_with_courses is not None
    return event_with_courses


async def update_event(
    db: AsyncSession, *, event: Event, actor: User, ip_address: str | None, fields: dict[str, Any]
) -> Event:
    for key, value in fields.items():
        setattr(event, key, value)
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=event.institution_id,
        action="event_updated",
        resource_type="event",
        resource_id=event.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return event


async def change_status(
    db: AsyncSession, *, event: Event, target: EventStatus, actor: User, ip_address: str | None
) -> Event:
    if not can_transition(event.status, target):
        raise InvalidTransitionError(f"No se puede pasar de {event.status} a {target}.")

    event.status = target
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=event.institution_id,
        action="event_status_changed",
        resource_type="event",
        resource_id=event.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"target": target.value},
    )
    return event


async def _padre_visibility_filter(db: AsyncSession, user: User) -> ColumnElement[bool]:
    """Arma en SQL la misma regla de visibilidad que `user_can_view_event`

    aplica a un solo recurso — necesario para poder paginar de verdad
    (Fase 36): filtrar en Python después de traer todo obligaría a
    "adivinar" cuántas filas pedir de más para llenar una página, y el
    `total` de la paginación tendría que recalcularse aparte. `PUBLICO` es
    visible sin excepción, incluso sin `Guardian` vinculado (mismo
    principio anti-BOLA del incidente de la Fase 5); `CURSOS_ESPECIFICOS`
    se resuelve con un `IN` contra los cursos reales del acudiente, nunca
    confiando en nada que venga del cliente.
    """
    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        return Event.visibility == EventVisibility.PUBLICO

    course_ids = await enrollments_repo.list_course_ids_for_guardian(db, guardian.id)
    conditions = [
        Event.visibility == EventVisibility.PUBLICO,
        Event.visibility == EventVisibility.SOLO_PADRES,
    ]
    if course_ids:
        conditions.append(
            and_(
                Event.visibility == EventVisibility.CURSOS_ESPECIFICOS,
                Event.id.in_(
                    select(EventCourse.event_id).where(EventCourse.course_id.in_(course_ids))
                ),
            )
        )
    return or_(*conditions)


async def _estudiante_visibility_filter(db: AsyncSession, user: User) -> ColumnElement[bool]:
    """Mismo motivo que `_padre_visibility_filter`, pero con la regla

    distinta de un ESTUDIANTE (Fase 38, ver `user_can_view_event`):
    `SOLO_PADRES` nunca es visible, sin importar la matrícula.
    """
    student = await students_repo.get_by_user_id(db, user.id)
    if student is None:
        return Event.visibility == EventVisibility.PUBLICO

    course_ids = await enrollments_repo.list_course_ids_for_student(db, student.id)
    conditions = [Event.visibility == EventVisibility.PUBLICO]
    if course_ids:
        conditions.append(
            and_(
                Event.visibility == EventVisibility.CURSOS_ESPECIFICOS,
                Event.id.in_(
                    select(EventCourse.event_id).where(EventCourse.course_id.in_(course_ids))
                ),
            )
        )
    return or_(*conditions)


async def list_visible_events(
    db: AsyncSession, *, user: User, status: EventStatus | None, page: int, page_size: int
) -> tuple[list[Event], int]:
    visibility_filter = None
    if user.role.name == "PADRE":
        visibility_filter = await _padre_visibility_filter(db, user)
    elif user.role.name == "ESTUDIANTE":
        visibility_filter = await _estudiante_visibility_filter(db, user)
    return await events_repo.list_for_institution(
        db,
        require_institution_id(user),
        status=status,
        visibility_filter=visibility_filter,
        page=page,
        page_size=page_size,
    )
