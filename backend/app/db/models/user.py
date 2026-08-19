from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import UserStatus
from app.db.mixins import TimestampMixin
from app.db.models.institution import Institution
from app.db.models.rbac import Role


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Nullable a propósito (Fase 33): la única cuenta sin institución es un
    # Super Admin de plataforma (rol SUPERADMIN, ver `app.services.roles`) —
    # nunca una cuenta de institución (Director/Docente/Padre/Estudiante)
    # sin asignar. `require_permission` no depende de `institution_id`
    # (evalúa el permiso del rol contra la base, ver `role_has_permission`),
    # así que un Super Admin puede autenticarse sin romper ningún endpoint
    # existente — simplemente no tiene permisos de dominio de ninguna
    # institución, solo `platform:manage`.
    institution_id: Mapped[int | None] = mapped_column(ForeignKey("institutions.id"))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, native_enum=False, length=32, create_constraint=True),
        default=UserStatus.ACTIVO,
    )
    must_change_password: Mapped[bool] = mapped_column(default=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    role: Mapped[Role] = relationship()
    institution: Mapped[Institution | None] = relationship()
