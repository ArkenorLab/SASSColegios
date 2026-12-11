"""SQLAlchemy ORM models for Happy Face.

All business tables include `institution_id` from day one (low-cost
preparation for future multi-tenancy, per ARCHITECTURE.md).

Tables use soft delete (`deleted_at`) where business history must be
preserved — never hard-delete students, enrollments, or payments.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

if TYPE_CHECKING:  # pragma: no cover - typing only
    pass


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all ORM models."""


class TimestampMixin:
    """Adds created_at / updated_at to any model."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="now()", nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default="now()",
        onupdate="now()",
        nullable=False,
    )


class SoftDeleteMixin:
    """Adds soft-delete support. `deleted_at` is None when the row is live."""

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None


# ── Identity & Institution ──────────────────────────────────────────


class Institution(Base, TimestampMixin, SoftDeleteMixin):
    """Institution (guardería / colegio). Single-tenant for now."""

    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # "daycare" | "school"
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    config: Mapped[str] = mapped_column(Text, default="{}", nullable=False)

    users = relationship("User", back_populates="institution")


class Role(Base, TimestampMixin):
    """System role (Director, Teacher, Parent, Student)."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    users = relationship("User", back_populates="role")
    role_permissions = relationship("RolePermission", cascade="all, delete-orphan")


class Permission(Base, TimestampMixin):
    """Atomic permission: e.g. 'students:read', 'payments:write'."""

    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    role_permissions = relationship("RolePermission", cascade="all, delete-orphan")


class RolePermission(Base, TimestampMixin):
    """Many-to-many between roles and permissions."""

    __tablename__ = "role_permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id"), nullable=False, index=True
    )
    permission_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("permissions.id"), nullable=False, index=True
    )

    role = relationship("Role")
    permission = relationship("Permission")


class User(Base, TimestampMixin, SoftDeleteMixin):
    """A person account (director, teacher, parent/guardian, student)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    activated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    institution = relationship("Institution", back_populates="users")
    role = relationship("Role", back_populates="users")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    sent_messages = relationship("Message", back_populates="sender")


# ── Students & Guardians ────────────────────────────────────────────


class Student(Base, TimestampMixin, SoftDeleteMixin):
    """A student (child). Soft-deleted — never hard-deleted."""

    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    document_type: Mapped[str] = mapped_column(String(20), nullable=False)
    document_number: Mapped[str] = mapped_column(String(40), nullable=False)
    birth_date: Mapped[Date] = mapped_column(Date, nullable=False)
    gender: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    photo_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    address: Mapped[str] = mapped_column(Text, default="", nullable=False)
    city: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    medical_info: Mapped[str] = mapped_column(Text, default="", nullable=False)
    allergies: Mapped[str] = mapped_column(Text, default="", nullable=False)
    eps: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    emergency_contact: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extra_info: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("preinscrito", "matriculado", "activo", "suspendido", "retirado", "graduado", name="student_status"),
        default="preinscrito",
        nullable=False,
    )

    institution = relationship("Institution")
    enrollments = relationship("Enrollment", back_populates="student", cascade="all, delete-orphan")
    tuition_charges = relationship("TuitionCharge", back_populates="student", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="student", cascade="all, delete-orphan")


class Guardian(Base, TimestampMixin, SoftDeleteMixin):
    """A parent / guardian. One account, potentially multiple students."""

    __tablename__ = "guardians"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True
    )
    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    document_type: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    document_number: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    is_financial_responsible: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    user = relationship("User")
    student_links = relationship("StudentGuardian", back_populates="guardian")


class StudentGuardian(Base, TimestampMixin):
    """Relationship between a student and a guardian."""

    __tablename__ = "student_guardians"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id"), nullable=False, index=True
    )
    guardian_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("guardians.id"), nullable=False, index=True
    )
    relationship_type: Mapped[str] = mapped_column(
        Enum("padre", "madre", "acudiente", "otro", name="relationship_type"),
        default="otro",
        nullable=False,
    )
    is_primary_contact: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    financial_responsible: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    student = relationship("Student")
    guardian = relationship("Guardian", back_populates="student_links")


# ── Academic Structure ──────────────────────────────────────────────


class AcademicYear(Base, TimestampMixin, SoftDeleteMixin):
    """Academic year, e.g. 2027."""

    __tablename__ = "academic_years"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False)  # "2027"
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    institution = relationship("Institution")
    courses = relationship("Course", back_populates="academic_year", cascade="all, delete-orphan")
    academic_periods = relationship("AcademicPeriod", back_populates="academic_year", cascade="all, delete-orphan")
    enrollments = relationship("Enrollment", back_populates="academic_year", cascade="all, delete-orphan")


class Grade(Base, TimestampMixin, SoftDeleteMixin):
    """Grade level: Pre-Jardín, Jardín, Primero, etc. Configurable, not hardcoded."""

    __tablename__ = "grades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    institution = relationship("Institution")
    courses = relationship("Course", back_populates="grade", cascade="all, delete-orphan")


class Course(Base, TimestampMixin, SoftDeleteMixin):
    """A group within a grade and academic year, e.g. 'Primero A'."""

    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    grade_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grades.id"), nullable=False, index=True
    )
    academic_year_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_years.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(60), nullable=False)  # "Primero A"
    capacity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    grade = relationship("Grade", back_populates="courses")
    academic_year = relationship("AcademicYear", back_populates="courses")
    enrollments = relationship("Enrollment", back_populates="course", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="course", cascade="all, delete-orphan")


class AcademicPeriod(Base, TimestampMixin, SoftDeleteMixin):
    """Academic period within a year. Configurable count (2, 3, 4...)."""

    __tablename__ = "academic_periods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    academic_year_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_years.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(60), nullable=False)  # "Periodo 1"
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    end_date: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    academic_year = relationship("AcademicYear", back_populates="academic_periods")
    reports = relationship("Report", back_populates="academic_period", cascade="all, delete-orphan")


# ── Enrollments ─────────────────────────────────────────────────────


class Enrollment(Base, TimestampMixin, SoftDeleteMixin):
    """A student's enrollment in a course for an academic year."""

    __tablename__ = "enrollments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id"), nullable=False, index=True
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id"), nullable=False, index=True
    )
    academic_year_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_years.id"), nullable=False, index=True
    )
    enrollment_date: Mapped[Date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("pre_matricula", "pendiente", "matriculado", "cancelado", "retirado", name="enrollment_status"),
        default="pendiente",
        nullable=False,
    )
    contract_info: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    financial_status: Mapped[str] = mapped_column(String(30), default="al_dia", nullable=False)
    withdrawal_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    withdrawal_date: Mapped[Date | None] = mapped_column(Date, nullable=True, default=None)

    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")
    academic_year = relationship("AcademicYear", back_populates="enrollments")
    documents = relationship("EnrollmentDocument", back_populates="enrollment", cascade="all, delete-orphan")


class DocumentType(Base, TimestampMixin, SoftDeleteMixin):
    """A configurable required document type for enrollment."""

    __tablename__ = "document_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class EnrollmentDocument(Base, TimestampMixin):
    """A document uploaded for a specific enrollment."""

    __tablename__ = "enrollment_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("enrollments.id"), nullable=False, index=True
    )
    document_type_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("document_types.id"), nullable=False, index=True
    )
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    enrollment = relationship("Enrollment", back_populates="documents")
    document_type = relationship("DocumentType")


# ── Financial ───────────────────────────────────────────────────────


class TuitionCharge(Base, TimestampMixin, SoftDeleteMixin):
    """A monthly tuition charge for a student."""

    __tablename__ = "tuition_charges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id"), nullable=False, index=True
    )
    concept: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Numeric] = mapped_column(Numeric(12, 2), nullable=False)
    generated_date: Mapped[Date] = mapped_column(Date, nullable=False)
    due_date: Mapped[Date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("pendiente", "pagada", "vencida", "parcial", "anulada", name="charge_status"),
        default="pendiente",
        nullable=False,
    )
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    student = relationship("Student", back_populates="tuition_charges")
    payments = relationship("Payment", back_populates="charge", cascade="all, delete-orphan")
    adjustments = relationship("DiscountSurcharge", back_populates="charge", cascade="all, delete-orphan")


class Payment(Base, TimestampMixin, SoftDeleteMixin):
    """A payment against a tuition charge."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    charge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tuition_charges.id"), nullable=False, index=True
    )
    amount: Mapped[Numeric] = mapped_column(Numeric(12, 2), nullable=False)
    payment_date: Mapped[Date] = mapped_column(Date, nullable=False)
    method: Mapped[str] = mapped_column(
        Enum("efectivo", "transferencia", "tarjeta", "otro", name="payment_method"),
        default="efectivo",
        nullable=False,
    )
    reference: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    receipt_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recorded_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)

    charge = relationship("TuitionCharge", back_populates="payments")
    auditor = relationship("User")


class DiscountSurcharge(Base, TimestampMixin):
    """A discount or surcharge applied to a charge."""

    __tablename__ = "discounts_surcharges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    charge_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tuition_charges.id"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # "discount" | "surcharge"
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Numeric] = mapped_column(Numeric(12, 2), nullable=False)

    charge = relationship("TuitionCharge", back_populates="adjustments")


# ── Reports (Boletines) ─────────────────────────────────────────────


class Report(Base, TimestampMixin, SoftDeleteMixin):
    """A report card / boletín for a student."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id"), nullable=False, index=True
    )
    academic_period_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_periods.id"), nullable=False, index=True
    )
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    uploaded_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    replaced_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    final_average: Mapped[Numeric | None] = mapped_column(Numeric(4, 2), nullable=True)

    student = relationship("Student", back_populates="reports")
    academic_period = relationship("AcademicPeriod", back_populates="reports")
    grades = relationship("ReportGrade", back_populates="report", cascade="all, delete-orphan")


class ReportGrade(Base, TimestampMixin):
    """A grade (nota) within a report card."""

    __tablename__ = "report_grades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    report_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("reports.id"), nullable=False, index=True
    )
    subject_name: Mapped[str] = mapped_column(String(100), nullable=False)  # "Matemáticas"
    grade: Mapped[Numeric] = mapped_column(Numeric(4, 2), nullable=False)  # 4.50
    observation: Mapped[str] = mapped_column(Text, default="", nullable=False)

    report = relationship("Report", back_populates="grades")


# ── Conversations & Messages ────────────────────────────────────────

class Conversation(Base, TimestampMixin):
    """A conversation between users."""

    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    subject: Mapped[str] = mapped_column(String(200), default="", nullable=False)

    participants = relationship("ConversationParticipant", back_populates="conversation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class ConversationParticipant(Base, TimestampMixin):
    """A user participating in a conversation."""

    __tablename__ = "conversation_participants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("conversations.id"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default="now()", nullable=False)

    conversation = relationship("Conversation", back_populates="participants")
    user = relationship("User")


class Message(Base, TimestampMixin):
    """A message within a conversation."""

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("conversations.id"), nullable=False, index=True
    )
    sender_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    attachment_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default="now()", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    conversation = relationship("Conversation", back_populates="messages")
    sender = relationship("User", back_populates="sent_messages")


# ── Gallery ─────────────────────────────────────────────────────────


class Album(Base, TimestampMixin, SoftDeleteMixin):
    """A photo / video album."""

    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    privacy: Mapped[str] = mapped_column(String(20), default="parents", nullable=False)  # public | parents | courses

    media = relationship("Media", back_populates="album", cascade="all, delete-orphan")


class Media(Base, TimestampMixin, SoftDeleteMixin):
    """A photo or video file."""

    __tablename__ = "media"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    album_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("albums.id"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # "photo" | "video"
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default="now()", nullable=False)
    uploaded_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    privacy: Mapped[str] = mapped_column(String(20), default="parents", nullable=False)

    album = relationship("Album", back_populates="media")


# ── Audit Log ───────────────────────────────────────────────────────


class AuditLog(Base):
    """Immutable audit trail. No soft delete — this is the record of truth."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    result: Mapped[str] = mapped_column(String(20), default="success", nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default="now()", nullable=False, index=True
    )

    user = relationship("User")


# ── Settings ────────────────────────────────────────────────────────


class Setting(Base):
    """System / institution settings as key-value pairs."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("institutions.id"), nullable=False, index=True
    )
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="now()", onupdate="now()", nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "institution_id IS NOT NULL AND key != ''",
            name="ck_settings_not_empty",
        ),
    )