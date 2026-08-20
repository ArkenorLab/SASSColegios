import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def test_padre_cannot_read_mora_policy(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/settings/mora-policy")

    assert response.status_code == 403


async def test_director_gets_default_mora_policy_when_nothing_configured(
    client: AsyncClient,
) -> None:
    await _as_director(client)

    response = await client.get("/api/v1/settings/mora-policy")

    assert response.status_code == 200
    body = response.json()
    assert body["grace_days"] == 10
    assert body["auto_block"] is False
    assert body["blocked_actions"] == []


async def test_director_can_update_grace_days(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch("/api/v1/settings/mora-policy", json={"grace_days": 15})

    assert response.status_code == 200
    assert response.json()["grace_days"] == 15

    get_response = await client.get("/api/v1/settings/mora-policy")
    assert get_response.json()["grace_days"] == 15


async def test_update_mora_policy_rejects_negative_grace_days(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch("/api/v1/settings/mora-policy", json={"grace_days": -1})

    assert response.status_code == 422


async def test_update_mora_policy_rejects_unreasonably_large_grace_days(
    client: AsyncClient,
) -> None:
    await _as_director(client)

    response = await client.patch("/api/v1/settings/mora-policy", json={"grace_days": 9999})

    assert response.status_code == 422


async def test_mora_policy_update_recorded_in_audit_log(client: AsyncClient) -> None:
    await _as_director(client)

    await client.patch("/api/v1/settings/mora-policy", json={"grace_days": 20})

    audit_response = await client.get(
        "/api/v1/audit-logs", params={"action": "mora_policy_updated"}
    )
    assert audit_response.status_code == 200
    items = audit_response.json()["items"]
    assert any(item["extra"]["grace_days"] == 20 for item in items)
