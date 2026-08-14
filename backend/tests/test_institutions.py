import logging
import secrets

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")


def _unique_slug() -> str:
    return f"colegio-{secrets.token_hex(4)}"


async def test_signup_then_activate_then_login_sees_own_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    slug = _unique_slug()
    director_email = f"director-{slug}@example.internal"

    signup_response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Colegio de Prueba",
            "slug": slug,
            "institution_type": "COLEGIO",
            "director_email": director_email,
        },
    )
    assert signup_response.status_code == 201

    token_line = next(line for line in caplog.text.splitlines() if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")

    activate_response = await client.post(
        "/api/v1/auth/activate-staff-account",
        json={"token": token, "password": "ClaveDirector123!"},
    )
    assert activate_response.status_code == 200
    assert activate_response.json()["role"] == "DIRECTOR"

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": director_email, "password": "ClaveDirector123!"}
    )
    assert login_response.status_code == 200
    institution = login_response.json()["institution"]
    assert institution["slug"] == slug
    assert institution["name"] == "Colegio de Prueba"

    me_response = await client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["institution"]["slug"] == slug


async def test_signup_rejects_invalid_slug(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Otro Colegio",
            "slug": "-invalido-",
            "institution_type": "COLEGIO",
            "director_email": "otro@example.internal",
        },
    )
    assert response.status_code == 400


async def test_signup_rejects_duplicate_slug(client: AsyncClient) -> None:
    slug = _unique_slug()
    payload = {
        "institution_name": "Duplicado",
        "slug": slug,
        "institution_type": "GUARDERIA",
        "director_email": f"dup1-{slug}@example.internal",
    }
    first = await client.post("/api/v1/institutions/signup", json=payload)
    assert first.status_code == 201

    payload["director_email"] = f"dup2-{slug}@example.internal"
    second = await client.post("/api/v1/institutions/signup", json=payload)
    assert second.status_code == 409


async def test_signup_rejects_director_email_already_activated(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    email = f"repetido-{secrets.token_hex(4)}@example.internal"
    first = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Institución Uno",
            "slug": _unique_slug(),
            "institution_type": "GUARDERIA",
            "director_email": email,
        },
    )
    assert first.status_code == 201
    token_line = next(line for line in caplog.text.splitlines() if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    activate = await client.post(
        "/api/v1/auth/activate-staff-account",
        json={"token": token, "password": "ClaveDirector123!"},
    )
    assert activate.status_code == 200

    second = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Institución Dos",
            "slug": _unique_slug(),
            "institution_type": "GUARDERIA",
            "director_email": email,
        },
    )
    assert second.status_code == 409


async def test_get_branding_by_slug(client: AsyncClient) -> None:
    slug = _unique_slug()
    await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Institución Con Marca",
            "slug": slug,
            "institution_type": "COLEGIO",
            "director_email": f"marca-{slug}@example.internal",
        },
    )

    response = await client.get(f"/api/v1/institutions/by-slug/{slug}")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Institución Con Marca"
    assert body["slug"] == slug
    assert body["logo_url"] is None
    assert body["primary_color"] is None


async def test_get_branding_by_unknown_slug_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/institutions/by-slug/no-existe-este-slug")

    assert response.status_code == 404
