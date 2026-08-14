import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Role
from app.db.session import AsyncSessionLocal
from app.repositories import institutions as institutions_repo
from app.repositories import roles as roles_repo
from app.services.authorization import role_has_permission

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _get_seed_role(session: AsyncSession, name: str) -> Role:
    """Roles son por institución (Fase 25) — este archivo no pasa por el

    fixture `client` (usa `AsyncSessionLocal` directo contra la base de dev
    ya sembrada), así que hay que resolver primero la institución semilla
    ("happy-face") en vez de asumir que el nombre del rol es único.
    """
    institution = await institutions_repo.get_by_slug(session, "happy-face")
    assert institution is not None
    role = await roles_repo.get_by_name(session, name, institution.id)
    assert role is not None
    return role


async def test_director_has_users_manage_permission() -> None:
    async with AsyncSessionLocal() as session:
        role = await _get_seed_role(session, "DIRECTOR")

        assert await role_has_permission(session, role.id, "users:manage") is True


async def test_padre_does_not_have_users_manage_permission() -> None:
    async with AsyncSessionLocal() as session:
        role = await _get_seed_role(session, "PADRE")

        assert await role_has_permission(session, role.id, "users:manage") is False


async def test_unknown_permission_code_returns_false() -> None:
    async with AsyncSessionLocal() as session:
        role = await _get_seed_role(session, "DIRECTOR")

        assert await role_has_permission(session, role.id, "no:such:permission") is False
