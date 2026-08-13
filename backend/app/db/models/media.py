from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import AlbumPrivacy, MediaType
from app.db.mixins import TimestampMixin


class Album(Base, TimestampMixin):
    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    name: Mapped[str] = mapped_column(String(150))
    privacy: Mapped[AlbumPrivacy] = mapped_column(
        Enum(AlbumPrivacy, native_enum=False, length=32, create_constraint=True),
        default=AlbumPrivacy.SOLO_PADRES,
    )
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    media: Mapped[list["Media"]] = relationship(back_populates="album")
    courses: Mapped[list["AlbumCourse"]] = relationship(back_populates="album")


class AlbumCourse(Base):
    """Solo se usa cuando `Album.privacy == CURSOS_ESPECIFICOS`."""

    __tablename__ = "album_courses"

    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"), primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), primary_key=True)

    album: Mapped[Album] = relationship(back_populates="courses")


class Media(Base, TimestampMixin):
    __tablename__ = "media"

    id: Mapped[int] = mapped_column(primary_key=True)
    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"))
    media_type: Mapped[MediaType] = mapped_column(
        Enum(MediaType, native_enum=False, length=32, create_constraint=True)
    )
    file_url: Mapped[str] = mapped_column(String(500))
    thumbnail_url: Mapped[str | None] = mapped_column(String(500), default=None)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    album: Mapped[Album] = relationship(back_populates="media")
