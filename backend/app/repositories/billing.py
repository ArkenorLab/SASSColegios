from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.enums import TuitionChargeStatus
from app.db.models import Payment, PaymentConcept, Student, StudentGuardian, TuitionCharge


async def list_concepts(db: AsyncSession, institution_id: int) -> list[PaymentConcept]:
    stmt = (
        select(PaymentConcept)
        .where(PaymentConcept.institution_id == institution_id)
        .order_by(PaymentConcept.name)
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_concept(
    db: AsyncSession, institution_id: int, concept_id: int
) -> PaymentConcept | None:
    stmt = select(PaymentConcept).where(
        PaymentConcept.institution_id == institution_id, PaymentConcept.id == concept_id
    )
    return (await db.execute(stmt)).scalar_one_or_none()


def _with_relations(stmt: Select) -> Select:
    return stmt.options(
        selectinload(TuitionCharge.payments), selectinload(TuitionCharge.adjustments)
    )


async def get_charge(db: AsyncSession, institution_id: int, charge_id: int) -> TuitionCharge | None:
    stmt = _with_relations(
        select(TuitionCharge)
        .join(Student, Student.id == TuitionCharge.student_id)
        .where(Student.institution_id == institution_id, TuitionCharge.id == charge_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_for_student(db: AsyncSession, student_id: int) -> list[TuitionCharge]:
    stmt = _with_relations(
        select(TuitionCharge)
        .where(TuitionCharge.student_id == student_id)
        .order_by(TuitionCharge.due_date.desc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def search(
    db: AsyncSession,
    *,
    institution_id: int,
    guardian_id: int | None,
    status: TuitionChargeStatus | None,
    page: int,
    page_size: int,
) -> tuple[list[TuitionCharge], int]:
    stmt = (
        select(TuitionCharge)
        .join(Student, Student.id == TuitionCharge.student_id)
        .where(Student.institution_id == institution_id)
    )
    if guardian_id is not None:
        stmt = stmt.join(StudentGuardian, StudentGuardian.student_id == Student.id).where(
            StudentGuardian.guardian_id == guardian_id
        )
    if status is not None:
        stmt = stmt.where(TuitionCharge.status == status)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = _with_relations(stmt).order_by(TuitionCharge.due_date.desc())
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total


async def list_all_open_charges(db: AsyncSession, institution_id: int) -> list[TuitionCharge]:
    """Todas las mensualidades no pagadas ni anuladas — usado para recalcular

    mora (`app.services.billing.refresh_overdue_charges`).
    """
    stmt = _with_relations(
        select(TuitionCharge)
        .join(Student, Student.id == TuitionCharge.student_id)
        .where(
            Student.institution_id == institution_id,
            TuitionCharge.status.notin_([TuitionChargeStatus.PAGADA, TuitionChargeStatus.ANULADA]),
        )
    )
    return list((await db.execute(stmt)).scalars().all())


async def get_payment(db: AsyncSession, charge_id: int, payment_id: int) -> Payment | None:
    stmt = select(Payment).where(Payment.charge_id == charge_id, Payment.id == payment_id)
    return (await db.execute(stmt)).scalar_one_or_none()
