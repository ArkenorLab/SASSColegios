from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.db.enums import AdjustmentType, PaymentConceptType, PaymentStatus, TuitionChargeStatus
from app.db.models import DiscountSurcharge, Payment, PaymentConcept, TuitionCharge
from app.domain.billing import ChargeSummary


class PaymentConceptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    concept_type: PaymentConceptType


class PaymentConceptPublic(BaseModel):
    id: int
    name: str
    concept_type: PaymentConceptType
    active: bool

    @classmethod
    def from_model(cls, obj: PaymentConcept) -> "PaymentConceptPublic":
        return cls(id=obj.id, name=obj.name, concept_type=obj.concept_type, active=obj.active)


class TuitionChargeCreate(BaseModel):
    student_id: int
    enrollment_id: int
    concept_id: int
    period_label: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(gt=0)
    generated_at: date
    due_date: date


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    method: str = Field(min_length=1, max_length=50)


class VoidPaymentRequest(BaseModel):
    reason: str = Field(min_length=1)


class CancelChargeRequest(BaseModel):
    reason: str = Field(min_length=1)


class AdjustmentCreate(BaseModel):
    adjustment_type: AdjustmentType
    amount: Decimal | None = Field(default=None, gt=0)
    percentage: Decimal | None = Field(default=None, gt=0, le=100)
    reason: str = Field(min_length=1)

    @model_validator(mode="after")
    def exactly_one_value(self) -> "AdjustmentCreate":
        if (self.amount is None) == (self.percentage is None):
            raise ValueError("Debe indicar exactamente uno de: amount, percentage.")
        return self


class PaymentPublic(BaseModel):
    id: int
    amount: Decimal
    method: str
    paid_at: datetime
    receipt_number: str
    status: PaymentStatus
    void_reason: str | None

    @classmethod
    def from_model(cls, obj: Payment) -> "PaymentPublic":
        return cls(
            id=obj.id,
            amount=obj.amount,
            method=obj.method,
            paid_at=obj.paid_at,
            receipt_number=obj.receipt_number,
            status=obj.status,
            void_reason=obj.void_reason,
        )


class AdjustmentPublic(BaseModel):
    id: int
    adjustment_type: AdjustmentType
    amount: Decimal | None
    percentage: Decimal | None
    reason: str

    @classmethod
    def from_model(cls, obj: DiscountSurcharge) -> "AdjustmentPublic":
        return cls(
            id=obj.id,
            adjustment_type=obj.adjustment_type,
            amount=obj.amount,
            percentage=obj.percentage,
            reason=obj.reason,
        )


class TuitionChargePublic(BaseModel):
    id: int
    student_id: int
    concept_id: int
    period_label: str
    amount: Decimal
    due_date: date
    status: TuitionChargeStatus
    balance: Decimal
    paid: Decimal
    payments: list[PaymentPublic]
    adjustments: list[AdjustmentPublic]

    @classmethod
    def from_model(cls, obj: TuitionCharge, summary: ChargeSummary) -> "TuitionChargePublic":
        return cls(
            id=obj.id,
            student_id=obj.student_id,
            concept_id=obj.concept_id,
            period_label=obj.period_label,
            amount=obj.amount,
            due_date=obj.due_date,
            status=obj.status,
            balance=summary.balance,
            paid=summary.paid,
            payments=[PaymentPublic.from_model(p) for p in obj.payments],
            adjustments=[AdjustmentPublic.from_model(a) for a in obj.adjustments],
        )


class TuitionChargePageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class TuitionChargePage(BaseModel):
    items: list[TuitionChargePublic]
    meta: TuitionChargePageMeta


class RefreshOverdueResponse(BaseModel):
    updated: int
