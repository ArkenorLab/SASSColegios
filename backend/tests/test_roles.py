import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_padre_cannot_list_roles(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/roles")

    assert response.status_code == 403


async def test_director_can_list_roles_with_permissions(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.get("/api/v1/roles")

    assert response.status_code == 200
    roles = {r["name"]: r for r in response.json()}
    assert "DIRECTOR" in roles
    assert "PADRE" in roles
    director_codes = {p["code"] for p in roles["DIRECTOR"]["permissions"]}
    assert "users:manage" in director_codes
    padre_codes = {p["code"] for p in roles["PADRE"]["permissions"]}
    assert "users:manage" not in padre_codes
