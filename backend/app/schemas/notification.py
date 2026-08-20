from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.db.models import Notification


class NotificationPublic(BaseModel):
    id: int
    type: str
    payload: dict[str, Any]
    read_at: datetime | None
    created_at: datetime

    @classmethod
    def from_model(cls, obj: Notification) -> "NotificationPublic":
        return cls(
            id=obj.id,
            type=obj.type,
            payload=obj.payload,
            read_at=obj.read_at,
            created_at=obj.created_at,
        )


class NotificationPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class NotificationPage(BaseModel):
    items: list[NotificationPublic]
    meta: NotificationPageMeta


class UnreadCountPublic(BaseModel):
    unread: int
