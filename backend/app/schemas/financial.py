"""Esquemas Pydantic para pagos y cartera (DTOs de entrada/salida)."""

from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── TuitionCharge ──
class TuitionChargeBase(BaseModel):
    student_id: int
    concept: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0)
    generated_date: date
    due_date: date
    status: str = Field(default="pendiente", max_length=30)
    notes: str = Field(default="")


class TuitionChargeCreate(TuitionChargeBase):
    pass


class TuitionChargeUpdate(BaseModel):
    student_id: Optional[int] = None
    concept: Optional[str] = Field(default=None, min_length=1, max_length=200)
    amount: Optional[float] = Field(default=None, gt=0)
    generated_date: Optional[date] = None
    due_date: Optional[date] = None
    status: Optional[str] = Field(default=None, max_length=30)
    notes: Optional[str] = None


class TuitionChargeResponse(TuitionChargeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── Payment ──
class PaymentBase(BaseModel):
    charge_id: int
    amount: float = Field(gt=0)
    payment_date: date
    method: str = Field(default="efectivo", max_length=30)
    reference: str = Field(default="", max_length=80)
    receipt_url: str = Field(default="", max_length=500)
    notes: str = Field(default="")


class PaymentCreate(PaymentBase):
    pass


class PaymentUpdate(BaseModel):
    charge_id: Optional[int] = None
    amount: Optional[float] = Field(default=None, gt=0)
    payment_date: Optional[date] = None
    method: Optional[str] = Field(default=None, max_length=30)
    reference: Optional[str] = Field(default=None, max_length=80)
    receipt_url: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = None


class PaymentResponse(PaymentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    recorded_by: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── DiscountSurcharge ──
class DiscountSurchargeBase(BaseModel):
    charge_id: int
    type: str = Field(min_length=1, max_length=20)  # "discount" | "surcharge"
    reason: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0)


class DiscountSurchargeCreate(DiscountSurchargeBase):
    pass


class DiscountSurchargeUpdate(BaseModel):
    charge_id: Optional[int] = None
    type: Optional[str] = Field(default=None, min_length=1, max_length=20)
    reason: Optional[str] = Field(default=None, min_length=1, max_length=200)
    amount: Optional[float] = Field(default=None, gt=0)


class DiscountSurchargeResponse(DiscountSurchargeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str


# ── Cartera (summary) ──
class CarteraSummary(BaseModel):
    student_id: int
    student_name: str
    total_charged: float
    total_paid: float
    total_outstanding: float
    overdue_count: int
    status: str  # "al_dia" | "moroso"


class CarteraListResponse(BaseModel):
    items: list[CarteraSummary]
    total: int
    page: int
    page_size: int
    pages: int