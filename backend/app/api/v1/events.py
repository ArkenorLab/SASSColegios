"""Endpoints de eventos y calendario."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.schemas.phase12 import (
    EventCreate,
    EventResponse,
    EventUpdate,
)
from app.services.phase12 import EventService

router = APIRouter(prefix="/events", tags=["events"])


def _get_service(db: DBSession) -> EventService:
    return EventService(db=db)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    data: EventCreate,
    current_user: User = Depends(require_permission("events:write")),
    db: DBSession = Depends(),
) -> EventResponse:
    service = _get_service(db)
    event = await service.create(data, current_user.institution_id, current_user.id)
    return EventResponse.model_validate(event)


@router.get("", response_model=list[EventResponse])
async def list_events(
    course_id: int | None = None,
    current_user: User = Depends(require_permission("events:read")),
    db: DBSession = Depends(),
) -> list[EventResponse]:
    service = _get_service(db)
    events = await service.list(current_user.institution_id, course_id=course_id)
    return [EventResponse.model_validate(e) for e in events]


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    current_user: User = Depends(require_permission("events:read")),
    db: DBSession = Depends(),
) -> EventResponse:
    service = _get_service(db)
    event = await service.get(event_id, current_user.institution_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evento no encontrado")
    return EventResponse.model_validate(event)


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    data: EventUpdate,
    current_user: User = Depends(require_permission("events:write")),
    db: DBSession = Depends(),
) -> EventResponse:
    service = _get_service(db)
    event = await service.update(event_id, current_user.institution_id, data)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evento no encontrado")
    return EventResponse.model_validate(event)