from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Role, User


async def get_by_id(db: AsyncSession, user_id: int) -> User | None:
    return (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()


async def search(
    db: AsyncSession,
    institution_id: int,
    *,
    page: int,
    page_size: int,
    role_name: str | None = None,
) -> tuple[list[User], int]:
    stmt = (
        select(User).options(selectinload(User.role)).where(User.institution_id == institution_id)
    )
    if role_name is not None:
        stmt = stmt.join(Role, Role.id == User.role_id).where(Role.name == role_name)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    stmt = stmt.order_by(User.id).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()
    return list(rows), total


async def list_ids_by_role_name(db: AsyncSession, institution_id: int, role_name: str) -> list[int]:
    stmt = (
        select(User.id)
        .join(Role, Role.id == User.role_id)
        .where(User.institution_id == institution_id, Role.name == role_name)
    )
    return [row[0] for row in (await db.execute(stmt)).all()]


async def get_by_id_with_role(db: AsyncSession, user_id: int) -> User | None:
    stmt = (
        select(User)
        .options(selectinload(User.role), selectinload(User.institution))
        .where(User.id == user_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_emails_by_ids(db: AsyncSession, user_ids: list[int]) -> list[str]:
    if not user_ids:
        return []
    stmt = select(User.email).where(User.id.in_(user_ids))
    return [row[0] for row in (await db.execute(stmt)).all()]


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    stmt = select(User).options(selectinload(User.institution)).where(User.email == email)
    return (await db.execute(stmt)).scalar_one_or_none()
