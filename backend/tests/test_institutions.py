import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


def _unique_slug() -> str:
    return f"colegio-{secrets.token_hex(4)}"


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _signup_and_login_second_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> str:
    """Da de alta una segunda institución y deja al cliente logueado como su

    Director — mismo patrón que `test_roles.py`/`test_audit.py`. Devuelve
    el slug para poder consultar su marca pública después.
    """
    caplog.set_level(logging.INFO)
    slug = _unique_slug()
    email = f"director-{slug}@example.internal"
    signup_response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Colegio de Ajustes",
            "slug": slug,
            "institution_type": "COLEGIO",
            "director_email": email,
        },
    )
    assert signup_response.status_code == 201
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    activate_response = await client.post(
        "/api/v1/auth/activate-staff-account",
        json={"token": token, "password": "ClaveOtraInstitucion123!"},
    )
    assert activate_response.status_code == 200
    login_response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "ClaveOtraInstitucion123!"}
    )
    assert login_response.status_code == 200
    return slug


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

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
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
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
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


async def test_director_can_update_own_branding(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch(
        "/api/v1/institutions/me",
        json={
            "logo_url": "https://example.internal/logo.png",
            "primary_color": "#148B83",
            "accent_color": "#FFC93C",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["logo_url"] == "https://example.internal/logo.png"
    assert body["primary_color"] == "#148B83"
    assert body["accent_color"] == "#FFC93C"

    branding_response = await client.get(f"/api/v1/institutions/by-slug/{body['slug']}")
    assert branding_response.status_code == 200
    assert branding_response.json()["accent_color"] == "#FFC93C"


async def test_director_can_set_font_family(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch("/api/v1/institutions/me", json={"font_family": "poppins"})

    assert response.status_code == 200, response.text
    assert response.json()["font_family"] == "poppins"


async def test_update_branding_rejects_unknown_font_family(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch("/api/v1/institutions/me", json={"font_family": "comic-sans"})

    assert response.status_code == 422


async def test_update_branding_is_partial(client: AsyncClient) -> None:
    await _as_director(client)
    await client.patch("/api/v1/institutions/me", json={"primary_color": "#148B83"})

    response = await client.patch("/api/v1/institutions/me", json={"accent_color": "#FFC93C"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["primary_color"] == "#148B83"
    assert body["accent_color"] == "#FFC93C"


async def test_update_branding_rejects_invalid_color(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch(
        "/api/v1/institutions/me", json={"primary_color": "no-es-un-color"}
    )

    assert response.status_code == 422


async def test_update_branding_rejects_invalid_logo_url(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.patch(
        "/api/v1/institutions/me", json={"logo_url": "javascript:alert(1)"}
    )

    assert response.status_code == 422


async def test_padre_cannot_update_branding(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.patch("/api/v1/institutions/me", json={"primary_color": "#148B83"})

    assert response.status_code == 403


async def test_update_branding_does_not_affect_other_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    happy_face_slug = "happy-face"
    other_slug = await _signup_and_login_second_institution(client, caplog)

    response = await client.patch("/api/v1/institutions/me", json={"accent_color": "#123456"})
    assert response.status_code == 200, response.text
    assert response.json()["slug"] == other_slug

    happy_face_branding = await client.get(f"/api/v1/institutions/by-slug/{happy_face_slug}")
    assert happy_face_branding.status_code == 200
    assert happy_face_branding.json()["accent_color"] != "#123456"


async def test_branding_update_recorded_in_audit_log(client: AsyncClient) -> None:
    await _as_director(client)

    update_response = await client.patch(
        "/api/v1/institutions/me", json={"accent_color": "#FFC93C"}
    )
    assert update_response.status_code == 200, update_response.text

    log_response = await client.get(
        "/api/v1/audit-logs",
        params={"action": "institution_branding_updated", "page_size": 200},
    )

    assert log_response.status_code == 200
    entries = log_response.json()["items"]
    assert any(e["resource_type"] == "institution" for e in entries)


def _fake_png(marker: bytes = b"logo-institucional") -> bytes:
    return b"\x89PNG\r\n\x1a\n" + marker


async def test_director_uploads_and_downloads_real_logo(client: AsyncClient) -> None:
    await _as_director(client)

    upload_response = await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("logo.png", _fake_png(), "image/png")},
    )

    assert upload_response.status_code == 200, upload_response.text
    body = upload_response.json()
    assert body["logo_url"] is not None
    assert body["logo_url"].startswith("/api/v1/institutions/logo/download/")

    download_response = await client.get(body["logo_url"])
    assert download_response.status_code == 200
    assert download_response.headers["content-type"] == "image/png"
    assert download_response.content == _fake_png()


async def test_uploaded_logo_wins_over_pasted_url(client: AsyncClient) -> None:
    await _as_director(client)
    await client.patch(
        "/api/v1/institutions/me", json={"logo_url": "https://example.internal/logo.png"}
    )

    upload_response = await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("logo.png", _fake_png(), "image/png")},
    )

    assert upload_response.status_code == 200, upload_response.text
    assert upload_response.json()["logo_url"].startswith("/api/v1/institutions/logo/download/")


async def test_pasting_logo_url_clears_previously_uploaded_logo(client: AsyncClient) -> None:
    await _as_director(client)
    await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("logo.png", _fake_png(), "image/png")},
    )

    patch_response = await client.patch(
        "/api/v1/institutions/me", json={"logo_url": "https://example.internal/logo-nuevo.png"}
    )

    assert patch_response.status_code == 200, patch_response.text
    assert patch_response.json()["logo_url"] == "https://example.internal/logo-nuevo.png"


async def test_upload_logo_rejects_invalid_content(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("nota.txt", b"esto no es una imagen", "image/png")},
    )

    assert response.status_code == 400


async def test_upload_logo_rejects_oversized_file(client: AsyncClient) -> None:
    await _as_director(client)

    oversized = _fake_png(b"x" * (2 * 1024 * 1024 + 1))
    response = await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("logo.png", oversized, "image/png")},
    )

    assert response.status_code == 400


async def test_padre_cannot_upload_logo(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("logo.png", _fake_png(), "image/png")},
    )

    assert response.status_code == 403


async def test_logo_upload_recorded_in_audit_log(client: AsyncClient) -> None:
    await _as_director(client)

    upload_response = await client.post(
        "/api/v1/institutions/me/logo",
        files={"file": ("logo.png", _fake_png(), "image/png")},
    )
    assert upload_response.status_code == 200, upload_response.text

    log_response = await client.get(
        "/api/v1/audit-logs",
        params={"action": "institution_logo_uploaded", "page_size": 200},
    )

    assert log_response.status_code == 200
    entries = log_response.json()["items"]
    assert any(e["resource_type"] == "institution" for e in entries)
