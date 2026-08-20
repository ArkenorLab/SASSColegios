import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.notification import (
    NotificationPage,
    NotificationPageMeta,
    NotificationPublic,
    UnreadCountPublic,
)
from app.services import notifications as notifications_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationPage)
async def list_notifications(
    unread_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationPage:
    items, total = await notifications_service.list_notifications(
        db, user_id=user.id, unread_only=unread_only, page=page, page_size=page_size
    )
    pages = math.ceil(total / page_size) if total else 0
    return NotificationPage(
        items=[NotificationPublic.from_model(n) for n in items],
        meta=NotificationPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/unread-count", response_model=UnreadCountPublic)
async def get_unread_count(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UnreadCountPublic:
    unread = await notifications_service.get_unread_count(db, user_id=user.id)
    return UnreadCountPublic(unread=unread)


@router.post("/{notification_id}/read", response_model=NotificationPublic)
async def mark_notification_read(
    notification_id: int,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationPublic:
    try:
        notification = await notifications_service.mark_as_read(
            db, user_id=user.id, notification_id=notification_id
        )
    except notifications_service.NotificationNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    return NotificationPublic.from_model(notification)


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_notifications_read(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await notifications_service.mark_all_as_read(db, user_id=user.id)
