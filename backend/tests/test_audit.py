import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def test_padre_cannot_read_audit_log(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/audit-logs")

    assert response.status_code == 403


async def test_student_creation_appears_in_audit_log(client: AsyncClient) -> None:
    await _as_director(client)

    create_response = await client.post(
        "/api/v1/students",
        json={
            "first_name": "Auditoria",
            "last_name": "Test",
            "birth_date": "2021-01-01",
            "sex": "F",
        },
    )
    student_id = create_response.json()["id"]

    log_response = await client.get(
        "/api/v1/audit-logs", params={"action": "student_created", "page_size": 200}
    )

    assert log_response.status_code == 200
    entries = log_response.json()["items"]
    assert any(e["resource_type"] == "student" and e["resource_id"] == student_id for e in entries)


async def test_audit_log_pagination_meta(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.get("/api/v1/audit-logs", params={"page": 1, "page_size": 5})

    assert response.status_code == 200
    meta = response.json()["meta"]
    assert meta["page"] == 1
    assert meta["page_size"] == 5
    assert len(response.json()["items"]) <= 5
