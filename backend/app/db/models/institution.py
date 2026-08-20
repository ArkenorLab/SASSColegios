from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import BillingMode, InstitutionStatus, InstitutionType
from app.db.mixins import TimestampMixin


class Institution(Base, TimestampMixin):
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(50), unique=True)
    type: Mapped[InstitutionType] = mapped_column(
        Enum(InstitutionType, native_enum=False, length=32, create_constraint=True)
    )
    billing_mode: Mapped[BillingMode] = mapped_column(
        Enum(BillingMode, native_enum=False, length=32, create_constraint=True)
    )
    # Gestión de plataforma (Fase 33) — un Super Admin sin institución
    # propia puede suspender una institución (ej. no pagó) sin borrar sus
    # datos. Una institución `SUSPENDIDA` no puede loguearse (ver
    # `app.services.auth.authenticate`), pero nada se elimina.
    status: Mapped[InstitutionStatus] = mapped_column(
        Enum(InstitutionStatus, native_enum=False, length=32, create_constraint=True),
        default=InstitutionStatus.ACTIVA,
    )
    # Marca por tenant (Fase 24 — SaaS). `logo_url` es una URL externa
    # pegada a mano (se mantiene como opción simple para quien ya tiene su
    # logo en un CDN propio). `logo_storage_key` (Fase 29) es la key de
    # `FileStorage` de un logo subido de verdad — cuando está presente,
    # `InstitutionBrandingPublic.from_model` genera una URL de descarga
    # firmada a partir de ella y le gana a `logo_url` (ver ese archivo);
    # nunca los dos a la vez con sentido, cada `PATCH .../me` o subida
    # nueva limpia el otro campo.
    logo_url: Mapped[str | None] = mapped_column(String(500), default=None)
    logo_storage_key: Mapped[str | None] = mapped_column(String(300), default=None)
    primary_color: Mapped[str | None] = mapped_column(String(7), default=None)
    # Acento decorativo independiente de `primary_color` (Fase 26) — usado
    # donde el color primario ya ocupa el fondo y un segundo tono hace
    # falta para que algo siga contrastando (ver AdminShell).
    accent_color: Mapped[str | None] = mapped_column(String(7), default=None)
    # Tipografía (Fase 35) — guarda la CLAVE de una fuente de un catálogo
    # cerrado (ver `app.services.institutions.FONT_CHOICES`), nunca el
    # nombre de fuente libre: permitir texto arbitrario abriría la puerta a
    # una fuente inexistente (layout roto en silencio) sin ganar nada, ya
    # que el frontend de todos modos solo puede aplicar una fuente que haya
    # empaquetado de antemano (`next/font/google`, sin red en runtime).
    font_family: Mapped[str | None] = mapped_column(String(20), default=None)

    academic_years: Mapped[list["AcademicYear"]] = relationship(back_populates="institution")
    grades: Mapped[list["Grade"]] = relationship(back_populates="institution")


class AcademicYear(Base, TimestampMixin):
    __tablename__ = "academic_years"
    __table_args__ = (UniqueConstraint("institution_id", "year"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    year: Mapped[int] = mapped_column(Integer)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    is_current: Mapped[bool] = mapped_column(default=False)

    institution: Mapped[Institution] = relationship(back_populates="academic_years")
    periods: Mapped[list["AcademicPeriod"]] = relationship(
        back_populates="academic_year", order_by="AcademicPeriod.order"
    )
    courses: Mapped[list["Course"]] = relationship(back_populates="academic_year")


class AcademicPeriod(Base, TimestampMixin):
    __tablename__ = "academic_periods"
    __table_args__ = (UniqueConstraint("academic_year_id", "order"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id"))
    name: Mapped[str] = mapped_column(String(100))
    order: Mapped[int] = mapped_column(Integer)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)

    academic_year: Mapped[AcademicYear] = relationship(back_populates="periods")


class Grade(Base, TimestampMixin):
    __tablename__ = "grades"
    __table_args__ = (UniqueConstraint("institution_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    name: Mapped[str] = mapped_column(String(100))
    order: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(default=True)

    institution: Mapped[Institution] = relationship(back_populates="grades")
    courses: Mapped[list["Course"]] = relationship(back_populates="grade")


class Course(Base, TimestampMixin):
    __tablename__ = "courses"
    __table_args__ = (UniqueConstraint("grade_id", "academic_year_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    grade_id: Mapped[int] = mapped_column(ForeignKey("grades.id"))
    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id"))
    name: Mapped[str] = mapped_column(String(100))
    capacity: Mapped[int | None] = mapped_column(Integer, default=None)
    active: Mapped[bool] = mapped_column(default=True)

    grade: Mapped[Grade] = relationship(back_populates="courses")
    academic_year: Mapped[AcademicYear] = relationship(back_populates="courses")
