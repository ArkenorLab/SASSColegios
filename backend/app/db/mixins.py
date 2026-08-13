from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class SoftDeleteMixin:
    """Nunca hacer DELETE físico en tablas con historial (ver DATABASE.md).

    `deleted_at` es la fuente de verdad de si un registro está "borrado";
    los queries de negocio deben filtrar explícitamente por
    `deleted_at.is_(None)`, nunca asumir un default a nivel de ORM.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
