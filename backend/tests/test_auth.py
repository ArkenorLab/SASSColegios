import logging

import pytest
from httpx import AsyncClient

from tests.factories import create_user

# El engine async de la app es un singleton atado al loop donde se crea (ver
# pyproject.toml). Forzamos explícitamente el loop de sesión también para
# los tests, no solo para fixtures, o cada test vuelve a romper el pool.
pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_login_success_sets_cookie_and_returns_user(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")

    response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "CorrectPass123!"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == user.email
    assert body["role"] == "PADRE"
    assert "session_id" in response.cookies


async def test_login_wrong_password_returns_401(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")

    response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "WrongPassword!"}
    )

    assert response.status_code == 401


async def test_login_unknown_email_returns_generic_401(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "no-existe@example.internal", "password": "whatever123"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Correo o contraseña incorrectos."


async def test_me_without_session_returns_401(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401


async def test_me_with_valid_session_returns_current_user(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")
    await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "CorrectPass123!"}
    )

    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == user.email


async def test_logout_invalidates_session(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")
    await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "CorrectPass123!"}
    )

    logout_response = await client.post("/api/v1/auth/logout")
    assert logout_response.status_code == 200

    me_response = await client.get("/api/v1/auth/me")
    assert me_response.status_code == 401


async def test_change_password_wrong_current_returns_400(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")
    await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "CorrectPass123!"}
    )

    response = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "NotTheRealOne", "new_password": "BrandNewPass456!"},
    )

    assert response.status_code == 400


async def test_change_password_success_forces_relogin(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")
    await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "CorrectPass123!"}
    )

    change_response = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "CorrectPass123!", "new_password": "BrandNewPass456!"},
    )
    assert change_response.status_code == 200

    # La contraseña invalida TODAS las sesiones, incluida la que se usó para
    # cambiarla — el usuario debe volver a iniciar sesión.
    me_response = await client.get("/api/v1/auth/me")
    assert me_response.status_code == 401

    relogin_response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "BrandNewPass456!"}
    )
    assert relogin_response.status_code == 200


async def test_account_locks_after_max_failed_attempts(client: AsyncClient) -> None:
    user = await create_user(password="CorrectPass123!")

    for _ in range(5):
        await client.post(
            "/api/v1/auth/login", json={"email": user.email, "password": "WrongPassword!"}
        )

    response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "CorrectPass123!"}
    )

    assert response.status_code == 423


async def test_forgot_password_then_reset_allows_login_with_new_password(
    client: AsyncClient, caplog
) -> None:
    caplog.set_level(logging.INFO)
    user = await create_user(password="CorrectPass123!")

    forgot_response = await client.post("/api/v1/auth/forgot-password", json={"email": user.email})
    assert forgot_response.status_code == 200

    # El "envío" de correo en desarrollo escribe al log (ver
    # app.infrastructure.email.ConsoleEmailSender) — se extrae el token de ahí.
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 1 hora): ")[-1].strip().rstrip("'\"")

    reset_response = await client.post(
        "/api/v1/auth/reset-password", json={"token": token, "new_password": "AfterReset789!"}
    )
    assert reset_response.status_code == 200

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": "AfterReset789!"}
    )
    assert login_response.status_code == 200


async def test_forgot_password_unknown_email_returns_generic_message(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "no-existe@example.internal"}
    )

    assert response.status_code == 200
    assert "Si el correo existe" in response.json()["message"]
