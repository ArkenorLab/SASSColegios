import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


def _guardian_payload(**overrides) -> dict:
    payload = {
        "first_name": "Carlos",
        "last_name": "Ramírez",
        "doc_type": "CC",
        "doc_number": f"G{secrets.token_hex(5)}",
        "phone": "+57 300 0000000",
        "email": f"padre-{secrets.token_hex(5)}@example.internal",
    }
    payload.update(overrides)
    return payload


async def test_padre_cannot_create_guardian(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post("/api/v1/guardians", json=_guardian_payload())

    assert response.status_code == 403


async def test_director_creates_guardian(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.post("/api/v1/guardians", json=_guardian_payload())

    assert response.status_code == 201
    assert response.json()["has_account"] is False


async def test_duplicate_guardian_document_returns_409(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    payload = _guardian_payload()
    first = await client.post("/api/v1/guardians", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/guardians", json=payload)
    assert second.status_code == 409


async def test_full_activation_and_scoped_access_flow(client: AsyncClient, caplog) -> None:
    """El flujo completo: Director crea estudiante + acudiente, los vincula,

    dispara la activación de cuenta, el acudiente activa su cuenta con el
    token del correo de desarrollo, inicia sesión, y ve exactamente a su
    hijo — nada más. Esto amarra las Fases 4, 5 y 6 de punta a punta.
    """
    caplog.set_level(logging.INFO)

    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    student_response = await client.post(
        "/api/v1/students",
        json={
            "first_name": "Sofía",
            "last_name": "Ramírez",
            "birth_date": "2020-04-12",
            "sex": "F",
        },
    )
    student_id = student_response.json()["id"]

    guardian_payload = _guardian_payload()
    guardian_response = await client.post("/api/v1/guardians", json=guardian_payload)
    guardian_id = guardian_response.json()["id"]

    link_response = await client.post(
        f"/api/v1/students/{student_id}/guardians",
        json={"guardian_id": guardian_id, "relationship_type": "PADRE", "is_primary_contact": True},
    )
    assert link_response.status_code == 201
    assert link_response.json()["guardian"]["id"] == guardian_id

    create_account_response = await client.post(f"/api/v1/guardians/{guardian_id}/create-account")
    assert create_account_response.status_code == 200

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")

    activate_response = await client.post(
        "/api/v1/auth/activate-account", json={"token": token, "password": "NuevaClave123!"}
    )
    assert activate_response.status_code == 200

    # El acudiente inicia sesión con la contraseña que él mismo definió.
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": guardian_payload["email"], "password": "NuevaClave123!"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["role"] == "PADRE"

    list_response = await client.get("/api/v1/students")
    items = list_response.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == student_id

    detail_response = await client.get(f"/api/v1/students/{student_id}")
    assert detail_response.status_code == 200

    profile_response = await client.get("/api/v1/guardians/me")
    assert profile_response.status_code == 200
    assert profile_response.json()["id"] == guardian_id


async def test_cannot_create_account_twice(client: AsyncClient, caplog) -> None:
    caplog.set_level(logging.INFO)
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    guardian_response = await client.post("/api/v1/guardians", json=_guardian_payload())
    guardian_id = guardian_response.json()["id"]

    first = await client.post(f"/api/v1/guardians/{guardian_id}/create-account")
    assert first.status_code == 200

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-account", json={"token": token, "password": "NuevaClave123!"}
    )

    second = await client.post(f"/api/v1/guardians/{guardian_id}/create-account")
    assert second.status_code == 400


async def test_unlink_guardian_removes_access(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    student_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Leo", "last_name": "Ríos", "birth_date": "2019-01-01", "sex": "M"},
    )
    student_id = student_response.json()["id"]

    guardian_response = await client.post("/api/v1/guardians", json=_guardian_payload())
    guardian_id = guardian_response.json()["id"]

    await client.post(
        f"/api/v1/students/{student_id}/guardians",
        json={"guardian_id": guardian_id, "relationship_type": "MADRE"},
    )

    unlink_response = await client.delete(f"/api/v1/students/{student_id}/guardians/{guardian_id}")
    assert unlink_response.status_code == 204

    links_response = await client.get(f"/api/v1/students/{student_id}/guardians")
    assert links_response.json() == []


async def test_duplicate_link_returns_409(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    student_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Nina", "last_name": "Ortiz", "birth_date": "2019-01-01", "sex": "F"},
    )
    student_id = student_response.json()["id"]
    guardian_response = await client.post("/api/v1/guardians", json=_guardian_payload())
    guardian_id = guardian_response.json()["id"]

    link_payload = {"guardian_id": guardian_id, "relationship_type": "ACUDIENTE"}
    first = await client.post(f"/api/v1/students/{student_id}/guardians", json=link_payload)
    assert first.status_code == 201

    second = await client.post(f"/api/v1/students/{student_id}/guardians", json=link_payload)
    assert second.status_code == 409
