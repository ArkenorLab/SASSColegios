from datetime import date
from decimal import Decimal

from app.db.enums import TuitionChargeStatus
from app.domain.billing import compute_status


def test_no_payment_before_due_date_is_pendiente() -> None:
    status = compute_status(
        balance=Decimal("100"),
        paid=Decimal("0"),
        due_date=date(2026, 6, 10),
        grace_days=10,
        today=date(2026, 6, 5),
        current_status=TuitionChargeStatus.PENDIENTE,
    )
    assert status == TuitionChargeStatus.PENDIENTE


def test_partial_payment_before_due_date_is_parcial() -> None:
    status = compute_status(
        balance=Decimal("40"),
        paid=Decimal("60"),
        due_date=date(2026, 6, 10),
        grace_days=10,
        today=date(2026, 6, 5),
        current_status=TuitionChargeStatus.PENDIENTE,
    )
    assert status == TuitionChargeStatus.PARCIAL


def test_fully_paid_is_pagada_even_if_overdue() -> None:
    status = compute_status(
        balance=Decimal("0"),
        paid=Decimal("100"),
        due_date=date(2026, 1, 1),
        grace_days=10,
        today=date(2026, 6, 5),
        current_status=TuitionChargeStatus.PARCIAL,
    )
    assert status == TuitionChargeStatus.PAGADA


def test_within_grace_period_is_not_overdue_yet() -> None:
    status = compute_status(
        balance=Decimal("100"),
        paid=Decimal("0"),
        due_date=date(2026, 6, 1),
        grace_days=10,
        today=date(2026, 6, 10),
        current_status=TuitionChargeStatus.PENDIENTE,
    )
    assert status == TuitionChargeStatus.PENDIENTE


def test_past_grace_period_is_vencida() -> None:
    status = compute_status(
        balance=Decimal("100"),
        paid=Decimal("0"),
        due_date=date(2026, 6, 1),
        grace_days=10,
        today=date(2026, 6, 12),
        current_status=TuitionChargeStatus.PENDIENTE,
    )
    assert status == TuitionChargeStatus.VENCIDA


def test_anulada_never_changes() -> None:
    status = compute_status(
        balance=Decimal("100"),
        paid=Decimal("0"),
        due_date=date(2020, 1, 1),
        grace_days=10,
        today=date(2026, 6, 12),
        current_status=TuitionChargeStatus.ANULADA,
    )
    assert status == TuitionChargeStatus.ANULADA
