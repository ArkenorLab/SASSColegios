from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Guardian, StudentGuardian


def _base_query(institution_id: int) -> Select:
    return select(Guardian).where(Guardian.institution_id == institution_id)


async def get_by_user_id(db: AsyncSession, user_id: int) -> Guardian | None:
    return (
        await db.execute(select(Guardian).where(Guardian.user_id == user_id))
    ).scalar_one_or_none()


async def list_user_ids_for_student(db: AsyncSession, student_id: int) -> list[int]:
    """Cuentas de los acudientes de un estudiante (Fase 39: notificaciones) —

    solo las que sí tienen cuenta propia (`Guardian.user_id` puede ser nulo:
    ver `Fase 26`), y sin duplicar destinatarios si el mismo acudiente
    aparece más de una vez por algún motivo.
    """
    stmt = (
        select(Guardian.user_id)
        .join(StudentGuardian, StudentGuardian.guardian_id == Guardian.id)
        .where(StudentGuardian.student_id == student_id, Guardian.user_id.is_not(None))
        .distinct()
    )
    return [row[0] for row in (await db.execute(stmt)).all()]


async def get_by_id(db: AsyncSession, institution_id: int, guardian_id: int) -> Guardian | None:
    stmt = _base_query(institution_id).where(Guardian.id == guardian_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_document(
    db: AsyncSession, institution_id: int, doc_type: str, doc_number: str
) -> Guardian | None:
    stmt = _base_query(institution_id).where(
        Guardian.doc_type == doc_type, Guardian.doc_number == doc_number
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def search(
    db: AsyncSession, *, institution_id: int, q: str | None, page: int, page_size: int
) -> tuple[list[Guardian], int]:
    stmt = _base_query(institution_id)

    if q:
        pattern = f"%{q.strip().lower()}%"
        full_name = func.lower(Guardian.first_name + " " + Guardian.last_name)
        stmt = stmt.where(full_name.like(pattern) | func.lower(Guardian.doc_number).like(pattern))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = (
        stmt.order_by(Guardian.last_name, Guardian.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()

    return list(rows), total
