from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.enums import AdjustmentType, PaymentConceptType, PaymentStatus, TuitionChargeStatus
from app.db.mixins import TimestampMixin


class PaymentConcept(Base, TimestampMixin):
    __tablename__ = "payment_concepts"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    name: Mapped[str] = mapped_column(String(150))
    concept_type: Mapped[PaymentConceptType] = mapped_column(
        Enum(PaymentConceptType, native_enum=False, length=32, create_constraint=True)
    )
    active: Mapped[bool] = mapped_column(default=True)


class TuitionCharge(Base, TimestampMixin):
    """Mensualidad: un cargo generado sobre un estudiante para un periodo."""

    __tablename__ = "tuition_charges"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"))
    concept_id: Mapped[int] = mapped_column(ForeignKey("payment_concepts.id"))
    period_label: Mapped[str] = mapped_column(String(100))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    generated_at: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date] = mapped_column(Date)
    status: Mapped[TuitionChargeStatus] = mapped_column(
        Enum(TuitionChargeStatus, native_enum=False, length=32, create_constraint=True),
        default=TuitionChargeStatus.PENDIENTE,
    )

    payments: Mapped[list["Payment"]] = relationship(back_populates="charge")
    adjustments: Mapped[list["DiscountSurcharge"]] = relationship(back_populates="charge")


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    charge_id: Mapped[int] = mapped_column(ForeignKey("tuition_charges.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    method: Mapped[str] = mapped_column(String(50))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    registered_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    receipt_number: Mapped[str] = mapped_column(String(50), unique=True)
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus, native_enum=False, length=32, create_constraint=True),
        default=PaymentStatus.ACTIVO,
    )
    void_reason: Mapped[str | None] = mapped_column(Text, default=None)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    charge: Mapped[TuitionCharge] = relationship(back_populates="payments")


class DiscountSurcharge(Base, TimestampMixin):
    __tablename__ = "discounts_surcharges"

    id: Mapped[int] = mapped_column(primary_key=True)
    charge_id: Mapped[int] = mapped_column(ForeignKey("tuition_charges.id"))
    adjustment_type: Mapped[AdjustmentType] = mapped_column(
        Enum(AdjustmentType, native_enum=False, length=32, create_constraint=True)
    )
    amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), default=None)
    percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), default=None)
    reason: Mapped[str] = mapped_column(Text)
    approved_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    charge: Mapped[TuitionCharge] = relationship(back_populates="adjustments")
