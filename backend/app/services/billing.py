import secrets
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id
from app.db.enums import AdjustmentType, AuditResult, PaymentStatus, TuitionChargeStatus
from app.db.models import DiscountSurcharge, Payment, PaymentConcept, Student, TuitionCharge, User
from app.domain.billing import DEFAULT_GRACE_DAYS, summarize_charge
from app.repositories import billing as billing_repo
from app.repositories import guardians as guardians_repo
from app.repositories import settings as settings_repo
from app.services import notifications as notifications_service
from app.services.audit import record_audit_event


class BillingServiceError(Exception):
    pass


class OverpaymentError(BillingServiceError):
    pass


class ChargeClosedError(BillingServiceError):
    pass


def _generate_receipt_number() -> str:
    return f"REC-{date.today():%Y}-{secrets.token_hex(6).upper()}"


async def get_grace_days(db: AsyncSession, institution_id: int) -> int:
    policy = await settings_repo.get_value(db, institution_id, "mora_policy")
    if not policy:
        return DEFAULT_GRACE_DAYS
    return int(policy.get("grace_days", DEFAULT_GRACE_DAYS))


async def create_charge(
    db: AsyncSession,
    *,
    student: Student,
    concept: PaymentConcept,
    actor: User,
    ip_address: str | None,
    fields: dict[str, Any],
) -> TuitionCharge:
    charge = TuitionCharge(
        student_id=student.id,
        concept_id=concept.id,
        status=TuitionChargeStatus.PENDIENTE,
        **fields,
    )
    db.add(charge)
    await db.flush()
    # No tocar `charge.payments`/`charge.adjustments` aquí: ni leerlos ni
    # asignarlos. Ambas operaciones disparan un lazy-load (asignar necesita
    # el valor viejo para el unit of work), y un lazy-load implícito por
    # simple acceso a un atributo (no vía `await session.execute`) revienta
    # con MissingGreenlet en AsyncSession. El llamador debe volver a pedir el
    # cargo vía `billing_repo.get_charge` (con `selectinload`) antes de
    # serializarlo — mismo patrón que ya usa `enrollments` para sus documentos.

    guardian_user_ids = await guardians_repo.list_user_ids_for_student(db, student.id)
    await notifications_service.notify_many(
        db,
        user_ids=guardian_user_ids,
        type_="MENSUALIDAD_GENERADA",
        payload={
            "charge_id": charge.id,
            "student_id": student.id,
            "summary": (
                f"Se generó una nueva mensualidad para {student.first_name} "
                f"{student.last_name}."
            ),
        },
    )

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=student.institution_id,
        action="charge_created",
        resource_type="tuition_charge",
        resource_id=charge.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"student_id": student.id},
    )
    return charge


async def register_payment(
    db: AsyncSession,
    *,
    charge: TuitionCharge,
    amount: Decimal,
    method: str,
    actor: User,
    ip_address: str | None,
) -> Payment:
    if charge.status == TuitionChargeStatus.ANULADA:
        raise ChargeClosedError("Esta mensualidad está anulada, no se le pueden registrar pagos.")

    grace_days = await get_grace_days(db, require_institution_id(actor))
    summary = summarize_charge(charge, grace_days=grace_days)
    if amount > summary.balance:
        raise OverpaymentError(f"El monto excede el saldo pendiente ({summary.balance}).")

    payment = Payment(
        charge_id=charge.id,
        amount=amount,
        method=method,
        paid_at=datetime.now(UTC),
        registered_by_user_id=actor.id,
        receipt_number=_generate_receipt_number(),
        status=PaymentStatus.ACTIVO,
    )
    db.add(payment)
    charge.payments.append(payment)
    await db.flush()

    charge.status = summarize_charge(charge, grace_days=grace_days).status

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="payment_registered",
        resource_type="payment",
        resource_id=payment.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"charge_id": charge.id, "amount": str(amount)},
    )
    return payment


async def void_payment(
    db: AsyncSession,
    *,
    charge: TuitionCharge,
    payment: Payment,
    reason: str,
    actor: User,
    ip_address: str | None,
) -> Payment:
    if payment.status == PaymentStatus.ANULADO:
        raise BillingServiceError("Este pago ya está anulado.")

    payment.status = PaymentStatus.ANULADO
    payment.void_reason = reason
    payment.voided_at = datetime.now(UTC)

    grace_days = await get_grace_days(db, require_institution_id(actor))
    charge.status = summarize_charge(charge, grace_days=grace_days).status

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="payment_voided",
        resource_type="payment",
        resource_id=payment.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"charge_id": charge.id, "reason": reason},
    )
    return payment


async def add_adjustment(
    db: AsyncSession,
    *,
    charge: TuitionCharge,
    adjustment_type: AdjustmentType,
    amount: Decimal | None,
    percentage: Decimal | None,
    reason: str,
    actor: User,
    ip_address: str | None,
) -> DiscountSurcharge:
    adjustment = DiscountSurcharge(
        charge_id=charge.id,
        adjustment_type=adjustment_type,
        amount=amount,
        percentage=percentage,
        reason=reason,
        approved_by_user_id=actor.id,
    )
    db.add(adjustment)
    charge.adjustments.append(adjustment)
    await db.flush()

    grace_days = await get_grace_days(db, require_institution_id(actor))
    charge.status = summarize_charge(charge, grace_days=grace_days).status

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="charge_adjustment_added",
        resource_type="tuition_charge",
        resource_id=charge.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"type": adjustment_type.value},
    )
    return adjustment


async def cancel_charge(
    db: AsyncSession, *, charge: TuitionCharge, reason: str, actor: User, ip_address: str | None
) -> TuitionCharge:
    if charge.status == TuitionChargeStatus.PAGADA:
        raise BillingServiceError("No se puede anular una mensualidad ya pagada.")

    charge.status = TuitionChargeStatus.ANULADA
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="charge_cancelled",
        resource_type="tuition_charge",
        resource_id=charge.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"reason": reason},
    )
    return charge


async def refresh_overdue_charges(db: AsyncSession, *, institution_id: int) -> int:
    """Recalcula el estado de todas las mensualidades abiertas (ej.

    PENDIENTE → VENCIDA al pasar el periodo de gracia). Política aprobada:
    solo actualiza el estado visible en cartera, nunca bloquea nada por sí
    sola (ver ARCHITECTURE.md).
    """
    grace_days = await get_grace_days(db, institution_id)
    charges = await billing_repo.list_all_open_charges(db, institution_id)

    updated = 0
    for charge in charges:
        new_status = summarize_charge(charge, grace_days=grace_days).status
        if charge.status != new_status:
            charge.status = new_status
            updated += 1
            if new_status == TuitionChargeStatus.VENCIDA:
                guardian_user_ids = await guardians_repo.list_user_ids_for_student(
                    db, charge.student_id
                )
                await notifications_service.notify_many(
                    db,
                    user_ids=guardian_user_ids,
                    type_="MENSUALIDAD_VENCIDA",
                    payload={
                        "charge_id": charge.id,
                        "student_id": charge.student_id,
                        "summary": "Una mensualidad venció sin pago registrado.",
                    },
                )

    await db.commit()
    return updated
