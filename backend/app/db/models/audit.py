from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.enums import AuditResult


class AuditLog(Base):
    """Registro de auditoría — nunca se edita ni se borra (ver SECURITY.md)."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)
    # Nullable de verdad, no transitorio (Fase 25 — antes se dependía de
    # un JOIN a `User` para filtrar por institución, lo que filtraba
    # cross-tenant cualquier fila sin actor; ver auditoría de seguridad).
    # El único caso legítimo sin institución: un login fallido con un
    # correo que no corresponde a ninguna cuenta de ningún tenant.
    institution_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id"), default=None, index=True
    )
    action: Mapped[str] = mapped_column(String(100))
    resource_type: Mapped[str] = mapped_column(String(100))
    resource_id: Mapped[int | None] = mapped_column(Integer, default=None)
    ip_address: Mapped[str | None] = mapped_column(String(45), default=None)
    result: Mapped[AuditResult] = mapped_column(
        Enum(AuditResult, native_enum=False, length=32, create_constraint=True)
    )
    extra: Mapped[dict | None] = mapped_column(JSONB, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
