import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.enums import EventStatus
from app.db.models import User
from app.db.session import get_db
from app.repositories import events as events_repo
from app.schemas.event import (
    EventCreate,
    EventPage,
    EventPageMeta,
    EventPublic,
    EventStatusUpdate,
    EventUpdate,
)
from app.services import events as events_service
from app.services.authorization import user_can_view_event

router = APIRouter(prefix="/events", tags=["events"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("", response_model=EventPublic, status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreate,
    request: Request,
    user: User = Depends(require_permission("events:write")),
    db: AsyncSession = Depends(get_db),
) -> EventPublic:
    event = await events_service.create_event(
        db,
        institution_id=require_institution_id(user),
        actor=user,
        ip_address=_client_ip(request),
        fields=payload.model_dump(),
    )
    return EventPublic.from_model(event)


@router.get("", response_model=EventPage)
async def list_events(
    status_filter: EventStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("events:read")),
    db: AsyncSession = Depends(get_db),
) -> EventPage:
    events, total = await events_service.list_visible_events(
        db, user=user, status=status_filter, page=page, page_size=page_size
    )
    pages = math.ceil(total / page_size) if total else 0
    return EventPage(
        items=[EventPublic.from_model(e) for e in events],
        meta=EventPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/{event_id}", response_model=EventPublic)
async def get_event(
    event_id: int,
    user: User = Depends(require_permission("events:read")),
    db: AsyncSession = Depends(get_db),
) -> EventPublic:
    event = await events_repo.get_by_id(db, require_institution_id(user), event_id)
    if event is None or not await user_can_view_event(db, user, event):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Evento no encontrado.")
    return EventPublic.from_model(event)


@router.patch("/{event_id}", response_model=EventPublic)
async def update_event(
    event_id: int,
    payload: EventUpdate,
    request: Request,
    user: User = Depends(require_permission("events:write")),
    db: AsyncSession = Depends(get_db),
) -> EventPublic:
    event = await events_repo.get_by_id(db, require_institution_id(user), event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Evento no encontrado.")

    event = await events_service.update_event(
        db,
        event=event,
        actor=user,
        ip_address=_client_ip(request),
        fields=payload.model_dump(exclude_unset=True),
    )
    return EventPublic.from_model(event)


@router.post("/{event_id}/status", response_model=EventPublic)
async def change_event_status(
    event_id: int,
    payload: EventStatusUpdate,
    request: Request,
    user: User = Depends(require_permission("events:write")),
    db: AsyncSession = Depends(get_db),
) -> EventPublic:
    event = await events_repo.get_by_id(db, require_institution_id(user), event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Evento no encontrado.")

    try:
        event = await events_service.change_status(
            db, event=event, target=payload.status, actor=user, ip_address=_client_ip(request)
        )
    except events_service.InvalidTransitionError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return EventPublic.from_model(event)
