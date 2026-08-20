import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


def _student_payload(**overrides) -> dict:
    payload = {
        "first_name": "Ana",
        "last_name": "Gómez",
        "doc_type": "RC",
        "doc_number": None,
        "birth_date": "2022-03-10",
        "sex": "F",
    }
    payload.update(overrides)
    return payload


async def test_unauthenticated_request_returns_401(client: AsyncClient) -> None:
    response = await client.get("/api/v1/students")

    assert response.status_code == 401


async def test_padre_cannot_create_student(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post("/api/v1/students", json=_student_payload())

    assert response.status_code == 403


async def test_director_creates_and_retrieves_student(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    create_response = await client.post("/api/v1/students", json=_student_payload())
    assert create_response.status_code == 201
    body = create_response.json()
    assert body["first_name"] == "Ana"
    assert body["status"] == "PREINSCRITO"
    assert body["age"] >= 3

    get_response = await client.get(f"/api/v1/students/{body['id']}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == body["id"]


async def test_duplicate_document_returns_409(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    # Documento aleatorio: la base de dev/CI persiste entre corridas y un
    # valor fijo colisionaría con estudiantes creados en ejecuciones previas.
    payload = _student_payload(doc_number=f"D{secrets.token_hex(5)}")
    first = await client.post("/api/v1/students", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/students", json=payload)
    assert second.status_code == 409


async def test_future_birth_date_is_rejected(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.post("/api/v1/students", json=_student_payload(birth_date="2099-01-01"))

    assert response.status_code == 422


async def test_padre_without_linked_children_sees_empty_list(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    await client.post("/api/v1/students", json=_student_payload())

    padre_client_login = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre_client_login, "Pass1234!")

    response = await client.get("/api/v1/students")

    assert response.status_code == 200
    assert response.json()["items"] == []


async def test_padre_cannot_view_unrelated_student_by_id(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    create_response = await client.post("/api/v1/students", json=_student_payload())
    student_id = create_response.json()["id"]

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get(f"/api/v1/students/{student_id}")

    # 404, no 403: no confirmamos al padre que el estudiante existe.
    assert response.status_code == 404


async def test_update_student_changes_fields(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    create_response = await client.post("/api/v1/students", json=_student_payload())
    student_id = create_response.json()["id"]

    response = await client.patch(f"/api/v1/students/{student_id}", json={"city": "Bogotá"})

    assert response.status_code == 200
    assert response.json()["city"] == "Bogotá"


async def test_status_transition_valid_path(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    create_response = await client.post("/api/v1/students", json=_student_payload())
    student_id = create_response.json()["id"]

    response = await client.post(
        f"/api/v1/students/{student_id}/status", json={"status": "MATRICULADO"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "MATRICULADO"


async def test_status_transition_skipping_states_is_rejected(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    create_response = await client.post("/api/v1/students", json=_student_payload())
    student_id = create_response.json()["id"]

    response = await client.post(f"/api/v1/students/{student_id}/status", json={"status": "ACTIVO"})

    assert response.status_code == 400


async def test_delete_preinscrito_student_soft_deletes(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    create_response = await client.post("/api/v1/students", json=_student_payload())
    student_id = create_response.json()["id"]

    delete_response = await client.delete(f"/api/v1/students/{student_id}")
    assert delete_response.status_code == 204

    get_response = await client.get(f"/api/v1/students/{student_id}")
    assert get_response.status_code == 404


async def test_delete_matriculado_student_is_rejected(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    create_response = await client.post("/api/v1/students", json=_student_payload())
    student_id = create_response.json()["id"]
    await client.post(f"/api/v1/students/{student_id}/status", json={"status": "MATRICULADO"})

    delete_response = await client.delete(f"/api/v1/students/{student_id}")

    assert delete_response.status_code == 400


async def test_search_by_name_finds_student(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    await client.post("/api/v1/students", json=_student_payload(first_name="Valentina"))

    response = await client.get("/api/v1/students", params={"q": "valentina"})

    assert response.status_code == 200
    assert any(item["first_name"] == "Valentina" for item in response.json()["items"])


async def test_create_account_requires_email(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    student_id = (await client.post("/api/v1/students", json=_student_payload())).json()["id"]

    response = await client.post(f"/api/v1/students/{student_id}/create-account")

    assert response.status_code == 400


async def test_full_activation_and_scoped_access_flow(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """Mismo flujo de punta a punta que

    `test_guardians.test_full_activation_and_scoped_access_flow` — el
    Director le agrega un correo al estudiante, dispara la invitación, el
    propio estudiante activa su cuenta con el token real del correo de
    desarrollo, inicia sesión, y ve exactamente su propio registro — nada
    del resto de la institución (Fase 38).
    """
    caplog.set_level(logging.INFO)
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    email = f"estudiante-{secrets.token_hex(5)}@example.internal"
    student_id = (await client.post("/api/v1/students", json=_student_payload())).json()["id"]
    other_student_id = (
        await client.post("/api/v1/students", json=_student_payload(first_name="Otro"))
    ).json()["id"]

    update_response = await client.patch(f"/api/v1/students/{student_id}", json={"email": email})
    assert update_response.status_code == 200
    assert update_response.json()["has_account"] is False

    create_account_response = await client.post(f"/api/v1/students/{student_id}/create-account")
    assert create_account_response.status_code == 200

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")

    activate_response = await client.post(
        "/api/v1/auth/activate-student-account",
        json={"token": token, "password": "ClaveEstudiante123!"},
    )
    assert activate_response.status_code == 200

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "ClaveEstudiante123!"}
    )
    assert login_response.status_code == 200
    assert login_response.json()["role"] == "ESTUDIANTE"

    list_response = await client.get("/api/v1/students")
    items = list_response.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == student_id

    own_response = await client.get(f"/api/v1/students/{student_id}")
    assert own_response.status_code == 200

    other_response = await client.get(f"/api/v1/students/{other_student_id}")
    assert other_response.status_code == 404


async def test_cannot_create_student_account_twice(client: AsyncClient, caplog) -> None:
    caplog.set_level(logging.INFO)
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    email = f"estudiante-{secrets.token_hex(5)}@example.internal"
    student_id = (await client.post("/api/v1/students", json=_student_payload())).json()["id"]
    await client.patch(f"/api/v1/students/{student_id}", json={"email": email})

    first = await client.post(f"/api/v1/students/{student_id}/create-account")
    assert first.status_code == 200

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-student-account",
        json={"token": token, "password": "ClaveEstudiante123!"},
    )

    second = await client.post(f"/api/v1/students/{student_id}/create-account")
    assert second.status_code == 400
