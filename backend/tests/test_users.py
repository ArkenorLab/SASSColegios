import logging

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def test_padre_cannot_invite_staff(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/users/invite", json={"email": "nope@happyface.internal", "role_name": "DOCENTE"}
    )

    assert response.status_code == 403


async def test_cannot_invite_padre_role_directly(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.post(
        "/api/v1/users/invite",
        json={"email": "padre-directo@happyface.internal", "role_name": "PADRE"},
    )

    assert response.status_code == 400


async def test_cannot_invite_duplicate_email(client: AsyncClient) -> None:
    await _as_director(client)
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")

    response = await client.post(
        "/api/v1/users/invite", json={"email": director.email, "role_name": "DOCENTE"}
    )

    assert response.status_code == 409


async def test_invite_and_activate_staff_account(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await _as_director(client)

    email = "docente-nuevo@happyface.internal"
    invite_response = await client.post(
        "/api/v1/users/invite", json={"email": email, "role_name": "DOCENTE"}
    )
    assert invite_response.status_code == 201

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")

    activate_response = await client.post(
        "/api/v1/auth/activate-staff-account", json={"token": token, "password": "ClaveDocente123!"}
    )
    assert activate_response.status_code == 200
    body = activate_response.json()
    assert body["email"] == email
    assert body["role"] == "DOCENTE"

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "ClaveDocente123!"}
    )
    assert login_response.status_code == 200


async def test_list_users_requires_permission(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/users")

    assert response.status_code == 403


async def test_director_can_list_users(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.get("/api/v1/users")

    assert response.status_code == 200
    assert response.json()["meta"]["total"] >= 1


async def test_director_can_filter_users_by_role(client: AsyncClient) -> None:
    await _as_director(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")

    response = await client.get("/api/v1/users", params={"role": "DOCENTE", "page_size": 100})

    assert response.status_code == 200
    items = response.json()["items"]
    assert all(item["role"] == "DOCENTE" for item in items)
    assert any(item["id"] == docente.id for item in items)


async def test_director_can_deactivate_another_user(client: AsyncClient) -> None:
    await _as_director(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")

    response = await client.post(f"/api/v1/users/{docente.id}/status", json={"status": "INACTIVO"})

    assert response.status_code == 200
    assert response.json()["status"] == "INACTIVO"


async def test_director_cannot_deactivate_own_account(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.post(f"/api/v1/users/{director.id}/status", json={"status": "INACTIVO"})

    assert response.status_code == 400


async def test_director_can_force_password_change(client: AsyncClient) -> None:
    await _as_director(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")

    response = await client.post(f"/api/v1/users/{docente.id}/force-password-change")

    assert response.status_code == 200
    assert response.json()["must_change_password"] is True


async def test_director_cannot_force_own_password_change(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.post(f"/api/v1/users/{director.id}/force-password-change")

    assert response.status_code == 400


async def test_forced_password_change_blocks_target_on_next_request(client: AsyncClient) -> None:
    """Efecto real, no solo el campo en la respuesta: forzar la bandera

    bloquea al Docente en su siguiente request autenticado (sin necesitar
    loguearse de nuevo, ver el comentario en `services.users.
    force_password_change`) hasta que cambie su contraseña de verdad.
    """
    await _as_director(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await client.post(f"/api/v1/users/{docente.id}/force-password-change")

    await login(client, docente, "Pass1234!")
    blocked_response = await client.get("/api/v1/teacher-assignments/me")
    assert blocked_response.status_code == 403

    change_response = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Pass1234!", "new_password": "NuevaClaveDocente123!"},
    )
    assert change_response.status_code == 200

    # Cambiar la contraseña invalida todas las sesiones (comportamiento ya
    # existente de `services.auth.change_password`) — hace falta loguearse
    # de nuevo, esta vez con la contraseña nueva.
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": docente.email, "password": "NuevaClaveDocente123!"},
    )
    assert login_response.status_code == 200

    unblocked_response = await client.get("/api/v1/teacher-assignments/me")
    assert unblocked_response.status_code == 200
