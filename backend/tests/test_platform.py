import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_superadmin_user, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_superadmin(client: AsyncClient) -> None:
    superadmin = await create_superadmin_user(password="Pass1234!")
    await login(client, superadmin, "Pass1234!")


async def _signup_second_institution(client: AsyncClient, caplog: pytest.LogCaptureFixture) -> dict:
    """Da de alta una institución real y activa a su Director — mismo

    patrón que `test_institutions.py`. Devuelve slug/email/password para
    poder loguearse como ese Director más adelante en el mismo test.
    """
    caplog.set_level(logging.INFO)
    slug = f"colegio-plat-{secrets.token_hex(4)}"
    email = f"director-{slug}@example.internal"
    password = "ClavePlataforma123!"
    signup_response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Colegio de Plataforma",
            "slug": slug,
            "institution_type": "COLEGIO",
            "director_email": email,
        },
    )
    assert signup_response.status_code == 201, signup_response.text
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    activate_response = await client.post(
        "/api/v1/auth/activate-staff-account", json={"token": token, "password": password}
    )
    assert activate_response.status_code == 200, activate_response.text
    return {"slug": slug, "email": email, "password": password}


async def test_padre_cannot_list_institutions(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/platform/institutions")

    assert response.status_code == 403


async def test_director_cannot_list_institutions(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.get("/api/v1/platform/institutions")

    assert response.status_code == 403


async def test_superadmin_lists_institutions_with_director_emails(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    created = await _signup_second_institution(client, caplog)

    await _as_superadmin(client)
    response = await client.get("/api/v1/platform/institutions")

    assert response.status_code == 200, response.text
    by_slug = {inst["slug"]: inst for inst in response.json()}
    assert created["slug"] in by_slug
    assert created["email"] in by_slug[created["slug"]]["director_emails"]
    assert by_slug[created["slug"]]["status"] == "ACTIVA"
    assert "happy-face" in by_slug


async def test_superadmin_suspends_and_reactivates_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    created = await _signup_second_institution(client, caplog)

    await _as_superadmin(client)
    list_response = await client.get("/api/v1/platform/institutions")
    institution_id = next(
        inst["id"] for inst in list_response.json() if inst["slug"] == created["slug"]
    )

    suspend_response = await client.post(
        f"/api/v1/platform/institutions/{institution_id}/status", json={"status": "SUSPENDIDA"}
    )
    assert suspend_response.status_code == 200, suspend_response.text
    assert suspend_response.json()["status"] == "SUSPENDIDA"

    login_while_suspended = await client.post(
        "/api/v1/auth/login", json={"email": created["email"], "password": created["password"]}
    )
    assert login_while_suspended.status_code == 403

    await _as_superadmin(client)
    reactivate_response = await client.post(
        f"/api/v1/platform/institutions/{institution_id}/status", json={"status": "ACTIVA"}
    )
    assert reactivate_response.status_code == 200, reactivate_response.text

    login_after_reactivation = await client.post(
        "/api/v1/auth/login", json={"email": created["email"], "password": created["password"]}
    )
    assert login_after_reactivation.status_code == 200


async def test_suspending_unknown_institution_returns_404(client: AsyncClient) -> None:
    await _as_superadmin(client)

    response = await client.post(
        "/api/v1/platform/institutions/999999999/status", json={"status": "SUSPENDIDA"}
    )

    assert response.status_code == 404


async def test_superadmin_updates_institution_name_and_type(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    created = await _signup_second_institution(client, caplog)

    await _as_superadmin(client)
    list_response = await client.get("/api/v1/platform/institutions")
    institution_id = next(
        inst["id"] for inst in list_response.json() if inst["slug"] == created["slug"]
    )

    update_response = await client.patch(
        f"/api/v1/platform/institutions/{institution_id}",
        json={"name": "Colegio Renombrado", "type": "GUARDERIA"},
    )
    assert update_response.status_code == 200, update_response.text
    body = update_response.json()
    assert body["name"] == "Colegio Renombrado"
    assert body["type"] == "GUARDERIA"
    # El slug (URL de login) nunca cambia con esta edición.
    assert body["slug"] == created["slug"]


async def test_updating_unknown_institution_returns_404(client: AsyncClient) -> None:
    await _as_superadmin(client)

    response = await client.patch(
        "/api/v1/platform/institutions/999999999",
        json={"name": "x", "type": "COLEGIO"},
    )

    assert response.status_code == 404


async def test_director_cannot_update_institution(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.patch(
        "/api/v1/platform/institutions/1", json={"name": "x", "type": "COLEGIO"}
    )

    assert response.status_code == 403


async def test_platform_audit_log_is_cross_tenant_and_forbidden_to_director(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    created = await _signup_second_institution(client, caplog)

    await _as_superadmin(client)
    list_response = await client.get("/api/v1/platform/institutions")
    institution_id = next(
        inst["id"] for inst in list_response.json() if inst["slug"] == created["slug"]
    )
    await client.patch(
        f"/api/v1/platform/institutions/{institution_id}",
        json={"name": "Colegio Auditado", "type": "COLEGIO"},
    )

    log_response = await client.get(
        "/api/v1/platform/audit-logs",
        params={"action": "institution_updated", "page_size": 200},
    )
    assert log_response.status_code == 200, log_response.text
    entries = log_response.json()["items"]
    assert any(
        e["resource_type"] == "institution" and e["institution_name"] == "Colegio Auditado"
        for e in entries
    )

    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    forbidden_response = await client.get("/api/v1/platform/audit-logs")
    assert forbidden_response.status_code == 403


async def test_institution_status_change_recorded_in_that_institutions_audit_log(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    created = await _signup_second_institution(client, caplog)

    await _as_superadmin(client)
    list_response = await client.get("/api/v1/platform/institutions")
    institution_id = next(
        inst["id"] for inst in list_response.json() if inst["slug"] == created["slug"]
    )
    await client.post(
        f"/api/v1/platform/institutions/{institution_id}/status", json={"status": "SUSPENDIDA"}
    )
    # Reactivar para no dejar la institución de prueba suspendida y poder
    # loguearse como su Director a consultar su propio log de auditoría.
    await _as_superadmin(client)
    await client.post(
        f"/api/v1/platform/institutions/{institution_id}/status", json={"status": "ACTIVA"}
    )

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": created["email"], "password": created["password"]}
    )
    assert login_response.status_code == 200

    log_response = await client.get(
        "/api/v1/audit-logs",
        params={"action": "institution_status_changed", "page_size": 200},
    )
    assert log_response.status_code == 200
    entries = log_response.json()["items"]
    assert any(e["resource_type"] == "institution" for e in entries)
