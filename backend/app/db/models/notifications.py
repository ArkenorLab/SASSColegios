from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_id_read_at", "user_id", "read_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    type: Mapped[str] = mapped_column(String(100))
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    channel: Mapped[str] = mapped_column(String(20), default="INTERNAL")
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    # Fase 39: cada notificación es propia de un único usuario (a diferencia
    # de `Message`, que comparte el mismo registro entre participantes), así
    # que una columna simple alcanza — no hace falta una tabla de lectura
    # separada como `MessageRead`.
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
