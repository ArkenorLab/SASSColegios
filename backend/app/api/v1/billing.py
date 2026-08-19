import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.enums import TuitionChargeStatus
from app.db.models import PaymentConcept, TuitionCharge, User
from app.db.session import get_db
from app.domain.billing import summarize_charge
from app.repositories import billing as billing_repo
from app.repositories import enrollments as enrollments_repo
from app.repositories import guardians as guardians_repo
from app.repositories import students as students_repo
from app.schemas.billing import (
    AdjustmentCreate,
    CancelChargeRequest,
    PaymentConceptCreate,
    PaymentConceptPublic,
    PaymentCreate,
    RefreshOverdueResponse,
    TuitionChargeCreate,
    TuitionChargePage,
    TuitionChargePageMeta,
    TuitionChargePublic,
    VoidPaymentRequest,
)
from app.services import billing as billing_service
from app.services.authorization import user_can_view_charge

router = APIRouter(tags=["billing"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


async def _to_public(
    db: AsyncSession, charge: TuitionCharge, institution_id: int
) -> TuitionChargePublic:
    grace_days = await billing_service.get_grace_days(db, institution_id)
    summary = summarize_charge(charge, grace_days=grace_days)
    return TuitionChargePublic.from_model(charge, summary)


@router.post(
    "/payment-concepts", response_model=PaymentConceptPublic, status_code=status.HTTP_201_CREATED
)
async def create_payment_concept(
    payload: PaymentConceptCreate,
    user: User = Depends(require_permission("payments:write")),
    db: AsyncSession = Depends(get_db),
) -> PaymentConceptPublic:
    concept = PaymentConcept(institution_id=user.institution_id, **payload.model_dump())
    db.add(concept)
    await db.commit()
    return PaymentConceptPublic.from_model(concept)


@router.get("/payment-concepts", response_model=list[PaymentConceptPublic])
async def list_payment_concepts(
    user: User = Depends(require_permission("payments:read")), db: AsyncSession = Depends(get_db)
) -> list[PaymentConceptPublic]:
    concepts = await billing_repo.list_concepts(db, require_institution_id(user))
    return [PaymentConceptPublic.from_model(c) for c in concepts]


@router.post("/charges", response_model=TuitionChargePublic, status_code=status.HTTP_201_CREATED)
async def create_charge(
    payload: TuitionChargeCreate,
    request: Request,
    user: User = Depends(require_permission("payments:write")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), payload.student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    enrollment = await enrollments_repo.get_by_id(
        db, require_institution_id(user), payload.enrollment_id
    )
    if enrollment is None or enrollment.student_id != student.id:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Matrícula no encontrada para ese estudiante."
        )

    concept = await billing_repo.get_concept(db, require_institution_id(user), payload.concept_id)
    if concept is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Concepto de pago no encontrado.")

    created = await billing_service.create_charge(
        db,
        student=student,
        concept=concept,
        actor=user,
        ip_address=_client_ip(request),
        fields=payload.model_dump(exclude={"student_id", "concept_id"}),
    )
    # Re-consultar con `payments`/`adjustments` precargados: el objeto recién
    # creado no los trae, y accederlos sin `selectinload` en un AsyncSession
    # revienta con MissingGreenlet (ver el comentario en el servicio).
    charge = await billing_repo.get_charge(db, require_institution_id(user), created.id)
    assert charge is not None
    return await _to_public(db, charge, require_institution_id(user))


@router.get("/charges", response_model=TuitionChargePage)
async def list_charges(
    status_filter: TuitionChargeStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("payments:read")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePage:
    guardian_id: int | None = None
    if user.role.name == "PADRE":
        guardian = await guardians_repo.get_by_user_id(db, user.id)
        if guardian is None:
            return TuitionChargePage(
                items=[],
                meta=TuitionChargePageMeta(page=page, page_size=page_size, total=0, pages=0),
            )
        guardian_id = guardian.id

    charges, total = await billing_repo.search(
        db,
        institution_id=require_institution_id(user),
        guardian_id=guardian_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )

    grace_days = await billing_service.get_grace_days(db, require_institution_id(user))
    items = [
        TuitionChargePublic.from_model(c, summarize_charge(c, grace_days=grace_days))
        for c in charges
    ]
    pages = math.ceil(total / page_size) if total else 0
    return TuitionChargePage(
        items=items,
        meta=TuitionChargePageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.post("/charges/refresh-overdue", response_model=RefreshOverdueResponse)
async def refresh_overdue_charges(
    user: User = Depends(require_permission("payments:write")), db: AsyncSession = Depends(get_db)
) -> RefreshOverdueResponse:
    updated = await billing_service.refresh_overdue_charges(
        db, institution_id=require_institution_id(user)
    )
    return RefreshOverdueResponse(updated=updated)


@router.get("/charges/{charge_id}", response_model=TuitionChargePublic)
async def get_charge(
    charge_id: int,
    user: User = Depends(require_permission("payments:read")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePublic:
    charge = await billing_repo.get_charge(db, require_institution_id(user), charge_id)
    if charge is None or not await user_can_view_charge(db, user, charge):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mensualidad no encontrada.")
    return await _to_public(db, charge, require_institution_id(user))


@router.post("/charges/{charge_id}/payments", response_model=TuitionChargePublic)
async def register_payment(
    charge_id: int,
    payload: PaymentCreate,
    request: Request,
    user: User = Depends(require_permission("payments:write")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePublic:
    charge = await billing_repo.get_charge(db, require_institution_id(user), charge_id)
    if charge is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mensualidad no encontrada.")

    try:
        await billing_service.register_payment(
            db,
            charge=charge,
            amount=payload.amount,
            method=payload.method,
            actor=user,
            ip_address=_client_ip(request),
        )
    except billing_service.BillingServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return await _to_public(db, charge, require_institution_id(user))


@router.post("/charges/{charge_id}/payments/{payment_id}/void", response_model=TuitionChargePublic)
async def void_payment(
    charge_id: int,
    payment_id: int,
    payload: VoidPaymentRequest,
    request: Request,
    user: User = Depends(require_permission("payments:void")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePublic:
    charge = await billing_repo.get_charge(db, require_institution_id(user), charge_id)
    if charge is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mensualidad no encontrada.")

    payment = await billing_repo.get_payment(db, charge_id, payment_id)
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pago no encontrado.")

    try:
        await billing_service.void_payment(
            db,
            charge=charge,
            payment=payment,
            reason=payload.reason,
            actor=user,
            ip_address=_client_ip(request),
        )
    except billing_service.BillingServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return await _to_public(db, charge, require_institution_id(user))


@router.post("/charges/{charge_id}/adjustments", response_model=TuitionChargePublic)
async def add_adjustment(
    charge_id: int,
    payload: AdjustmentCreate,
    request: Request,
    user: User = Depends(require_permission("payments:write")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePublic:
    charge = await billing_repo.get_charge(db, require_institution_id(user), charge_id)
    if charge is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mensualidad no encontrada.")

    await billing_service.add_adjustment(
        db,
        charge=charge,
        adjustment_type=payload.adjustment_type,
        amount=payload.amount,
        percentage=payload.percentage,
        reason=payload.reason,
        actor=user,
        ip_address=_client_ip(request),
    )
    return await _to_public(db, charge, require_institution_id(user))


@router.post("/charges/{charge_id}/cancel", response_model=TuitionChargePublic)
async def cancel_charge(
    charge_id: int,
    payload: CancelChargeRequest,
    request: Request,
    user: User = Depends(require_permission("payments:write")),
    db: AsyncSession = Depends(get_db),
) -> TuitionChargePublic:
    charge = await billing_repo.get_charge(db, require_institution_id(user), charge_id)
    if charge is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mensualidad no encontrada.")

    try:
        await billing_service.cancel_charge(
            db, charge=charge, reason=payload.reason, actor=user, ip_address=_client_ip(request)
        )
    except billing_service.BillingServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return await _to_public(db, charge, require_institution_id(user))
