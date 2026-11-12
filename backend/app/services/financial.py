"""Servicio de pagos y cartera: mensualidades, pagos, descuentos/recargos."""

from datetime import date, datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (
    DiscountSurcharge,
    Payment,
    Student,
    TuitionCharge,
)
from app.schemas.financial import (
    DiscountSurchargeCreate,
    DiscountSurchargeUpdate,
    PaymentCreate,
    PaymentUpdate,
    TuitionChargeCreate,
    TuitionChargeUpdate,
)

settings = get_settings()


class FinancialService:
    """Lógica de negocio de pagos y cartera."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ── TuitionCharge ──
    async def create_charge(self, data: TuitionChargeCreate, institution_id: int) -> TuitionCharge:
        charge = TuitionCharge(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(charge)
        await self._db.commit()
        await self._db.refresh(charge)
        return charge

    async def get_charge(self, charge_id: int, institution_id: int) -> TuitionCharge | None:
        result = await self._db.execute(
            select(TuitionCharge).where(
                TuitionCharge.id == charge_id,
                TuitionCharge.institution_id == institution_id,
                TuitionCharge.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_charges(
        self,
        institution_id: int,
        student_id: int | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[TuitionCharge], int]:
        query = select(TuitionCharge).where(
            TuitionCharge.institution_id == institution_id,
            TuitionCharge.deleted_at.is_(None),
        )
        if student_id:
            query = query.where(TuitionCharge.student_id == student_id)
        if status:
            query = query.where(TuitionCharge.status == status)

        count_query = select(TuitionCharge).where(
            TuitionCharge.institution_id == institution_id,
            TuitionCharge.deleted_at.is_(None),
        )
        if student_id:
            count_query = count_query.where(TuitionCharge.student_id == student_id)
        if status:
            count_query = count_query.where(TuitionCharge.status == status)

        total_result = await self._db.execute(count_query)
        total = len(total_result.scalars().all())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        result = await self._db.execute(query)
        items = result.scalars().all()

        return items, total

    async def update_charge(
        self,
        charge_id: int,
        institution_id: int,
        data: TuitionChargeUpdate,
    ) -> TuitionCharge | None:
        charge = await self.get_charge(charge_id, institution_id)
        if charge is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(charge, field, value)
        await self._db.commit()
        await self._db.refresh(charge)
        return charge

    async def delete_charge(self, charge_id: int, institution_id: int) -> bool:
        charge = await self.get_charge(charge_id, institution_id)
        if charge is None:
            return False
        charge.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── Payment ──
    async def create_payment(
        self, data: PaymentCreate, institution_id: int, recorded_by: int
    ) -> Payment:
        payment = Payment(
            institution_id=institution_id,
            recorded_by=recorded_by,
            **data.model_dump(),
        )
        self._db.add(payment)
        await self._db.commit()
        await self._db.refresh(payment)

        # Actualizar estado de la carga si está completamente pagada
        charge = await self._db.execute(
            select(TuitionCharge).where(TuitionCharge.id == data.charge_id)
        )
        charge_obj = charge.scalar_one_or_none()
        if charge_obj:
            total_paid = await self._db.execute(
                select(func.sum(Payment.amount)).where(Payment.charge_id == data.charge_id)
            )
            total = total_paid.scalar() or 0
            if total >= charge_obj.amount:
                charge_obj.status = "pagada"
            elif total > 0:
                charge_obj.status = "parcial"
            await self._db.commit()

        return payment

    async def get_payment(self, payment_id: int, institution_id: int) -> Payment | None:
        result = await self._db.execute(
            select(Payment).where(
                Payment.id == payment_id,
                Payment.institution_id == institution_id,
                Payment.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_payments(
        self,
        institution_id: int,
        charge_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Payment], int]:
        query = select(Payment).where(
            Payment.institution_id == institution_id,
            Payment.deleted_at.is_(None),
        )
        if charge_id:
            query = query.where(Payment.charge_id == charge_id)

        count_query = select(Payment).where(
            Payment.institution_id == institution_id,
            Payment.deleted_at.is_(None),
        )
        if charge_id:
            count_query = count_query.where(Payment.charge_id == charge_id)

        total_result = await self._db.execute(count_query)
        total = len(total_result.scalars().all())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        result = await self._db.execute(query)
        items = result.scalars().all()

        return items, total

    async def update_payment(
        self,
        payment_id: int,
        institution_id: int,
        data: PaymentUpdate,
    ) -> Payment | None:
        payment = await self.get_payment(payment_id, institution_id)
        if payment is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(payment, field, value)
        await self._db.commit()
        await self._db.refresh(payment)
        return payment

    async def delete_payment(self, payment_id: int, institution_id: int) -> bool:
        payment = await self.get_payment(payment_id, institution_id)
        if payment is None:
            return False
        payment.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── DiscountSurcharge ──
    async def create_adjustment(
        self, data: DiscountSurchargeCreate, institution_id: int
    ) -> DiscountSurcharge:
        adj = DiscountSurcharge(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(adj)
        await self._db.commit()
        await self._db.refresh(adj)
        return adj

    async def list_adjustments(
        self,
        institution_id: int,
        charge_id: int | None = None,
    ) -> list[DiscountSurcharge]:
        query = select(DiscountSurcharge).where(
            DiscountSurcharge.institution_id == institution_id,
        )
        if charge_id:
            query = query.where(DiscountSurcharge.charge_id == charge_id)
        result = await self._db.execute(query)
        return result.scalars().all()

    # ── Cartera ──
    async def get_cartera(
        self,
        institution_id: int,
        page: int = 1,
        page_size: int = 20,
        morosos_only: bool = False,
    ) -> tuple[list[dict], int]:
        """Obtiene el estado de cartera por estudiante."""
        # Obtener estudiantes con matrículas activas en esta institución
        result = await self._db.execute(
            select(Student).where(
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
            )
        )
        students = result.scalars().all()

        cartera_items = []
        for student in students:
            # Sumar cargos
            charges_result = await self._db.execute(
                select(func.coalesce(func.sum(TuitionCharge.amount), 0)).where(
                    TuitionCharge.student_id == student.id,
                    TuitionCharge.institution_id == institution_id,
                    TuitionCharge.deleted_at.is_(None),
                )
            )
            total_charged = float(charges_result.scalar() or 0)

            # Sumar pagos
            payments_result = await self._db.execute(
                select(func.coalesce(func.sum(Payment.amount), 0)).join(
                    TuitionCharge, Payment.charge_id == TuitionCharge.id
                ).where(
                    TuitionCharge.student_id == student.id,
                    TuitionCharge.institution_id == institution_id,
                    Payment.deleted_at.is_(None),
                )
            )
            total_paid = float(payments_result.scalar() or 0)

            outstanding = total_charged - total_paid

            # Contar vencidas
            overdue_result = await self._db.execute(
                select(func.count(TuitionCharge.id)).where(
                    TuitionCharge.student_id == student.id,
                    TuitionCharge.institution_id == institution_id,
                    TuitionCharge.status == "vencida",
                    TuitionCharge.deleted_at.is_(None),
                )
            )
            overdue_count = overdue_result.scalar() or 0

            status_str = "moroso" if overdue_count > 0 or outstanding > 0 else "al_dia"

            if morosos_only and status_str == "al_dia":
                continue

            cartera_items.append({
                "student_id": student.id,
                "student_name": f"{student.first_name} {student.last_name}",
                "total_charged": round(total_charged, 2),
                "total_paid": round(total_paid, 2),
                "total_outstanding": round(outstanding, 2),
                "overdue_count": overdue_count,
                "status": status_str,
            })

        total = len(cartera_items)
        offset = (page - 1) * page_size
        paginated = cartera_items[offset : offset + page_size]

        return paginated, total