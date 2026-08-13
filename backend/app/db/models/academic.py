from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Report(Base, TimestampMixin):
    """Boletín. Nunca se sobreescribe: una nueva subida crea una versión

    nueva para el mismo estudiante+periodo y conserva las anteriores.
    """

    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("student_id", "academic_period_id", "version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id"))
    academic_period_id: Mapped[int] = mapped_column(ForeignKey("academic_periods.id"))
    file_url: Mapped[str] = mapped_column(String(500))
    version: Mapped[int] = mapped_column(Integer, default=1)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
