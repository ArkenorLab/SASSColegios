from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import GuardianRelationshipType, StudentStatus
from app.db.mixins import SoftDeleteMixin, TimestampMixin


class Student(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "students"
    __table_args__ = (UniqueConstraint("institution_id", "doc_type", "doc_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    # Cuenta propia del estudiante (Fase 38) — nullable a propósito, mismo
    # patrón que `Guardian.user_id`: la mayoría de los estudiantes (sobre
    # todo en una guardería) nunca tienen login propio, solo los que un
    # Director decide invitar. `email` es el correo de ESA cuenta, distinto
    # del contacto de emergencia — no tiene nada que ver con los acudientes.
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), unique=True, default=None)
    email: Mapped[str | None] = mapped_column(String(255), default=None)
    first_name: Mapped[str] = mapped_column(String(150))
    last_name: Mapped[str] = mapped_column(String(150))
    doc_type: Mapped[str | None] = mapped_column(String(20), default=None)
    doc_number: Mapped[str | None] = mapped_column(String(50), default=None)
    birth_date: Mapped[date] = mapped_column(Date)
    sex: Mapped[str] = mapped_column(String(1))
    photo_url: Mapped[str | None] = mapped_column(String(500), default=None)
    address: Mapped[str | None] = mapped_column(String(255), default=None)
    city: Mapped[str | None] = mapped_column(String(100), default=None)
    medical_info: Mapped[str | None] = mapped_column(Text, default=None)
    allergies: Mapped[str | None] = mapped_column(Text, default=None)
    eps: Mapped[str | None] = mapped_column(String(150), default=None)
    emergency_contact_name: Mapped[str | None] = mapped_column(String(150), default=None)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(30), default=None)
    status: Mapped[StudentStatus] = mapped_column(
        Enum(StudentStatus, native_enum=False, length=32, create_constraint=True),
        default=StudentStatus.PREINSCRITO,
    )

    guardian_links: Mapped[list["StudentGuardian"]] = relationship(back_populates="student")


class Guardian(Base, TimestampMixin):
    __tablename__ = "guardians"
    __table_args__ = (UniqueConstraint("institution_id", "doc_type", "doc_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), unique=True, default=None)
    first_name: Mapped[str] = mapped_column(String(150))
    last_name: Mapped[str] = mapped_column(String(150))
    doc_type: Mapped[str] = mapped_column(String(20))
    doc_number: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str | None] = mapped_column(String(30), default=None)
    email: Mapped[str | None] = mapped_column(String(255), default=None)
    address: Mapped[str | None] = mapped_column(String(255), default=None)

    student_links: Mapped[list["StudentGuardian"]] = relationship(back_populates="guardian")


class StudentGuardian(Base, TimestampMixin):
    __tablename__ = "student_guardians"
    __table_args__ = (UniqueConstraint("student_id", "guardian_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    guardian_id: Mapped[int] = mapped_column(ForeignKey("guardians.id"))
    relationship_type: Mapped[GuardianRelationshipType] = mapped_column(
        Enum(GuardianRelationshipType, native_enum=False, length=32, create_constraint=True)
    )
    is_primary_contact: Mapped[bool] = mapped_column(default=False)
    financial_responsible: Mapped[bool] = mapped_column(default=False)
    can_pickup: Mapped[bool] = mapped_column(default=True)

    student: Mapped[Student] = relationship(back_populates="guardian_links")
    guardian: Mapped[Guardian] = relationship(back_populates="student_links")
