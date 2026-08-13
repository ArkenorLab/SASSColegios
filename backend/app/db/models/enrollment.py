from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import DocumentRequirement, EnrollmentDocumentStatus, EnrollmentStatus
from app.db.mixins import SoftDeleteMixin, TimestampMixin


class Enrollment(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "academic_year_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    enrolled_by_guardian_id: Mapped[int | None] = mapped_column(
        ForeignKey("guardians.id"), default=None
    )
    status: Mapped[EnrollmentStatus] = mapped_column(
        Enum(EnrollmentStatus, native_enum=False, length=32, create_constraint=True),
        default=EnrollmentStatus.PRE_MATRICULA,
    )
    enrolled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    withdrawal_reason: Mapped[str | None] = mapped_column(Text, default=None)

    documents: Mapped[list["EnrollmentDocument"]] = relationship(back_populates="enrollment")


class DocumentType(Base, TimestampMixin):
    __tablename__ = "document_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    name: Mapped[str] = mapped_column(String(150))
    requirement: Mapped[DocumentRequirement] = mapped_column(
        Enum(DocumentRequirement, native_enum=False, length=32, create_constraint=True),
        default=DocumentRequirement.OBLIGATORIO,
    )
    active: Mapped[bool] = mapped_column(default=True)


class EnrollmentDocument(Base, TimestampMixin):
    __tablename__ = "enrollment_documents"
    __table_args__ = (UniqueConstraint("enrollment_id", "document_type_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"))
    status: Mapped[EnrollmentDocumentStatus] = mapped_column(
        Enum(EnrollmentDocumentStatus, native_enum=False, length=32, create_constraint=True),
        default=EnrollmentDocumentStatus.PENDIENTE,
    )
    file_url: Mapped[str | None] = mapped_column(String(500), default=None)
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    enrollment: Mapped[Enrollment] = relationship(back_populates="documents")
    document_type: Mapped[DocumentType] = relationship()
