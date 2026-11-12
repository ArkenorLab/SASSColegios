"""Tests de integración para endpoints de autenticación."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_login_invalid_credentials() -> None:
    response = client.post("/api/v1/auth/login", json={
        "email": "noexiste@test.com",
        "password": "wrong",
    })
    assert response.status_code == 401


def test_login_missing_fields() -> None:
    response = client.post("/api/v1/auth/login", json={})
    assert response.status_code == 422


def test_forgot_password_unknown_email() -> None:
    # No debe revelar si el email existe
    response = client.post("/api/v1/auth/forgot-password", json={
        "email": "noexiste@test.com",
    })
    assert response.status_code == 204


def test_me_without_session() -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401