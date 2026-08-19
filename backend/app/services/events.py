from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import AuditResult, EventStatus, EventVisibility
from app.db.models import Event, EventCourse, User
from app.domain.events import can_transition
from app.repositories import enrollments as enrollments_repo
from app.repositories import events as events_repo
from app.repositories import guardians as guardians_repo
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


async def list_visible_events(
    db: AsyncSession, *, user: User, status: EventStatus | None
) -> list[Event]:
    """Aplica la regla de visibilidad de una sola pasada (sin N+1): para un

    PADRE, resuelve una sola vez los cursos donde tiene hijos matriculados y
    filtra en memoria — el volumen de eventos de una institución pequeña
    hace que esto sea más simple y igual de correcto que repetir la consulta
    por evento (ver `user_can_view_event` para el chequeo de un solo
    recurso).
    """
    events = await events_repo.list_for_institution(db, require_institution_id(user), status=status)

    if user.role.name != "PADRE":
        return events

    # `PUBLICO` es visible sin excepción, incluso sin `Guardian` vinculado —
    # ver `user_can_view_event` para el razonamiento completo (mismo
    # principio anti-BOLA del incidente de la Fase 5).
    guardian = await guardians_repo.get_by_user_id(db, user.id)
    guardian_course_ids = (
        await enrollments_repo.list_course_ids_for_guardian(db, guardian.id)
        if guardian is not None
        else set()
    )

    visible = []
    for event in events:
        if event.visibility == EventVisibility.PUBLICO:
            visible.append(event)
        elif guardian is None:
            continue
        elif event.visibility == EventVisibility.SOLO_PADRES:
            visible.append(event)
        elif any(c.course_id in guardian_course_ids for c in event.courses):
            visible.append(event)
    return visible
