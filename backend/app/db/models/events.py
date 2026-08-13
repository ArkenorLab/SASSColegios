from datetime import date, time

from sqlalchemy import Date, Enum, ForeignKey, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import EventStatus, EventVisibility
from app.db.mixins import TimestampMixin


class Event(Base, TimestampMixin):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    event_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time | None] = mapped_column(Time, default=None)
    end_time: Mapped[time | None] = mapped_column(Time, default=None)
    location: Mapped[str | None] = mapped_column(String(255), default=None)
    visibility: Mapped[EventVisibility] = mapped_column(
        Enum(EventVisibility, native_enum=False, length=32, create_constraint=True),
        default=EventVisibility.SOLO_PADRES,
    )
    status: Mapped[EventStatus] = mapped_column(
        Enum(EventStatus, native_enum=False, length=32, create_constraint=True),
        default=EventStatus.PROGRAMADO,
    )
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    courses: Mapped[list["EventCourse"]] = relationship(back_populates="event")


class EventCourse(Base):
    """Solo se usa cuando `Event.visibility == CURSOS_ESPECIFICOS`."""

    __tablename__ = "event_courses"

    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), primary_key=True)

    event: Mapped[Event] = relationship(back_populates="courses")
