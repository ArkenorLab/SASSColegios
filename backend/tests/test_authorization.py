import pytest
from sqlalchemy import select

from app.db.models import Role
from app.db.session import AsyncSessionLocal
from app.services.authorization import role_has_permission

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_director_has_users_manage_permission() -> None:
    async with AsyncSessionLocal() as session:
        role = (await session.execute(select(Role).where(Role.name == "DIRECTOR"))).scalar_one()

        assert await role_has_permission(session, role.id, "users:manage") is True


async def test_padre_does_not_have_users_manage_permission() -> None:
    async with AsyncSessionLocal() as session:
        role = (await session.execute(select(Role).where(Role.name == "PADRE"))).scalar_one()

        assert await role_has_permission(session, role.id, "users:manage") is False


async def test_unknown_permission_code_returns_false() -> None:
    async with AsyncSessionLocal() as session:
        role = (await session.execute(select(Role).where(Role.name == "DIRECTOR"))).scalar_one()

        assert await role_has_permission(session, role.id, "no:such:permission") is False
