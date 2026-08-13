from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.db.enums import AdjustmentType, PaymentStatus, TuitionChargeStatus
from app.db.models import DiscountSurcharge, TuitionCharge

DEFAULT_GRACE_DAYS = 10


def _adjustment_amount(adjustment: DiscountSurcharge, base: Decimal) -> Decimal:
    """El schema (`AdjustmentCreate`) exige que venga `amount` XOR

    `percentage`; esta función es la única que necesita saberlo.
    """
    if adjustment.amount is not None:
        return adjustment.amount
    assert adjustment.percentage is not None
    return base * adjustment.percentage / 100


@dataclass(frozen=True)
class ChargeSummary:
    discounts: Decimal
    surcharges: Decimal
    paid: Decimal
    balance: Decimal
    status: TuitionChargeStatus


def compute_status(
    *,
    balance: Decimal,
    paid: Decimal,
    due_date: date,
    grace_days: int,
    today: date,
    current_status: TuitionChargeStatus,
) -> TuitionChargeStatus:
    """Política de mora aprobada: solo cambia el estado visible en cartera,

    nunca bloquea nada por sí sola (ver ARCHITECTURE.md / decisión #9).
    """
    if current_status == TuitionChargeStatus.ANULADA:
        return TuitionChargeStatus.ANULADA
    if balance <= 0:
        return TuitionChargeStatus.PAGADA
    if today > due_date + timedelta(days=grace_days):
        return TuitionChargeStatus.VENCIDA
    if paid > 0:
        return TuitionChargeStatus.PARCIAL
    return TuitionChargeStatus.PENDIENTE


def summarize_charge(
    charge: TuitionCharge, *, grace_days: int = DEFAULT_GRACE_DAYS, today: date | None = None
) -> ChargeSummary:
    """Recalcula saldo y estado a partir de los pagos/ajustes ya cargados en

    memoria (`charge.payments`/`charge.adjustments` deben venir con
    `selectinload` — ver `app.repositories.billing`). Es una función pura:
    no toca la base de datos.
    """
    today = today or date.today()

    discounts = sum(
        (
            _adjustment_amount(a, charge.amount)
            for a in charge.adjustments
            if a.adjustment_type == AdjustmentType.DESCUENTO
        ),
        Decimal("0"),
    )
    surcharges = sum(
        (
            _adjustment_amount(a, charge.amount)
            for a in charge.adjustments
            if a.adjustment_type == AdjustmentType.RECARGO
        ),
        Decimal("0"),
    )
    paid = sum(
        (p.amount for p in charge.payments if p.status == PaymentStatus.ACTIVO),
        Decimal("0"),
    )
    balance = charge.amount - discounts + surcharges - paid

    status = compute_status(
        balance=balance,
        paid=paid,
        due_date=charge.due_date,
        grace_days=grace_days,
        today=today,
        current_status=charge.status,
    )
    return ChargeSummary(
        discounts=discounts, surcharges=surcharges, paid=paid, balance=balance, status=status
    )
