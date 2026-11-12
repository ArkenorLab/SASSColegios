"""Endpoints de pagos y cartera: mensualidades, pagos, descuentos/recargos, cartera."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.schemas.financial import (
    CarteraListResponse,
    DiscountSurchargeCreate,
    DiscountSurchargeResponse,
    DiscountSurchargeUpdate,
    PaymentCreate,
    PaymentResponse,
    PaymentUpdate,
    TuitionChargeCreate,
    TuitionChargeResponse,
    TuitionChargeUpdate,
)
from app.services.financial import FinancialService

router = APIRouter(prefix="/charges", tags=["financial"])


def _get_service(db: DBSession) -> FinancialService:
    return FinancialService(db=db)


# ── Tuition Charges ──
@router.post("", response_model=TuitionChargeResponse, status_code=status.HTTP_201_CREATED)
async def create_charge(
    data: TuitionChargeCreate,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> TuitionChargeResponse:
    service = _get_service(db)
    charge = await service.create_charge(data, current_user.institution_id)
    return TuitionChargeResponse.model_validate(charge)


@router.get("", response_model=list[TuitionChargeResponse])
async def list_charges(
    student_id: int | None = Query(None),
    status: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("payments:read")),
    db: DBSession = Depends(),
) -> list[TuitionChargeResponse]:
    service = _get_service(db)
    items, _ = await service.list_charges(
        institution_id=current_user.institution_id,
        student_id=student_id,
        status=status,
        page=page,
        page_size=page_size,
    )
    return [TuitionChargeResponse.model_validate(c) for c in items]


@router.get("/{charge_id}", response_model=TuitionChargeResponse)
async def get_charge(
    charge_id: int,
    current_user: User = Depends(require_permission("payments:read")),
    db: DBSession = Depends(),
) -> TuitionChargeResponse:
    service = _get_service(db)
    charge = await service.get_charge(charge_id, current_user.institution_id)
    if charge is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mensualidad no encontrada")
    return TuitionChargeResponse.model_validate(charge)


@router.put("/{charge_id}", response_model=TuitionChargeResponse)
async def update_charge(
    charge_id: int,
    data: TuitionChargeUpdate,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> TuitionChargeResponse:
    service = _get_service(db)
    charge = await service.update_charge(charge_id, current_user.institution_id, data)
    if charge is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mensualidad no encontrada")
    return TuitionChargeResponse.model_validate(charge)


@router.delete("/{charge_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_charge(
    charge_id: int,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_charge(charge_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mensualidad no encontrada")


# ── Payments ──
@router.post("/{charge_id}/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    charge_id: int,
    data: PaymentCreate,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> PaymentResponse:
    # Sobrescribir charge_id con el de la ruta
    data.charge_id = charge_id
    service = _get_service(db)
    payment = await service.create_payment(data, current_user.institution_id, current_user.id)
    return PaymentResponse.model_validate(payment)


@router.get("/payments", response_model=list[PaymentResponse])
async def list_payments(
    charge_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("payments:read")),
    db: DBSession = Depends(),
) -> list[PaymentResponse]:
    service = _get_service(db)
    items, _ = await service.list_payments(
        institution_id=current_user.institution_id,
        charge_id=charge_id,
        page=page,
        page_size=page_size,
    )
    return [PaymentResponse.model_validate(p) for p in items]


@router.get("/payments/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    current_user: User = Depends(require_permission("payments:read")),
    db: DBSession = Depends(),
) -> PaymentResponse:
    service = _get_service(db)
    payment = await service.get_payment(payment_id, current_user.institution_id)
    if payment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pago no encontrado")
    return PaymentResponse.model_validate(payment)


@router.put("/payments/{payment_id}", response_model=PaymentResponse)
async def update_payment(
    payment_id: int,
    data: PaymentUpdate,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> PaymentResponse:
    service = _get_service(db)
    payment = await service.update_payment(payment_id, current_user.institution_id, data)
    if payment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pago no encontrado")
    return PaymentResponse.model_validate(payment)


@router.delete("/payments/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(
    payment_id: int,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_payment(payment_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pago no encontrado")


# ── Discounts/Surcharges ──
@router.post("/{charge_id}/adjustments", response_model=DiscountSurchargeResponse, status_code=status.HTTP_201_CREATED)
async def create_adjustment(
    charge_id: int,
    data: DiscountSurchargeCreate,
    current_user: User = Depends(require_permission("payments:write")),
    db: DBSession = Depends(),
) -> DiscountSurchargeResponse:
    data.charge_id = charge_id
    service = _get_service(db)
    adj = await service.create_adjustment(data, current_user.institution_id)
    return DiscountSurchargeResponse.model_validate(adj)


@router.get("/{charge_id}/adjustments", response_model=list[DiscountSurchargeResponse])
async def list_adjustments(
    charge_id: int,
    current_user: User = Depends(require_permission("payments:read")),
    db: DBSession = Depends(),
) -> list[DiscountSurchargeResponse]:
    service = _get_service(db)
    adjs = await service.list_adjustments(current_user.institution_id, charge_id=charge_id)
    return [DiscountSurchargeResponse.model_validate(a) for a in adjs]


# ── Cartera ──
@router.get("/cartera", response_model=CarteraListResponse)
async def get_cartera(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    morosos_only: bool = Query(False),
    current_user: User = Depends(require_permission("payments:read")),
    db: DBSession = Depends(),
) -> CarteraListResponse:
    service = _get_service(db)
    items, total = await service.get_cartera(
        institution_id=current_user.institution_id,
        page=page,
        page_size=page_size,
        morosos_only=morosos_only,
    )
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    return CarteraListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )