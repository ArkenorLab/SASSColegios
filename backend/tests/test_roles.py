import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _get_role_id(client: AsyncClient, name: str) -> tuple[int, list[str]]:
    response = await client.get("/api/v1/roles")
    role = next(r for r in response.json() if r["name"] == name)
    return role["id"], [p["code"] for p in role["permissions"]]


async def _signup_and_login_second_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """Da de alta una segunda institución (Fase 25 — Role por institución)

    y deja al cliente logueado como su Director, para probar aislamiento
    cross-tenant real — `create_user` siempre usa la primera institución
    (Happy Face), así que no sirve para simular una segunda.
    """
    caplog.set_level(logging.INFO)
    slug = f"colegio-roles-{secrets.token_hex(4)}"
    email = f"director-{slug}@example.internal"
    signup_response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Colegio de Roles",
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


async def test_padre_cannot_list_roles(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/roles")

    assert response.status_code == 403


async def test_director_can_list_roles_with_permissions(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")

    response = await client.get("/api/v1/roles")

    assert response.status_code == 200
    roles = {r["name"]: r for r in response.json()}
    assert "DIRECTOR" in roles
    assert "PADRE" in roles
    director_codes = {p["code"] for p in roles["DIRECTOR"]["permissions"]}
    assert "users:manage" in director_codes
    padre_codes = {p["code"] for p in roles["PADRE"]["permissions"]}
    assert "users:manage" not in padre_codes


async def test_director_can_update_role_permissions(client: AsyncClient) -> None:
    await _as_director(client)
    role_id, codes = await _get_role_id(client, "DOCENTE")
    assert "gallery:write" not in codes

    response = await client.put(
        f"/api/v1/roles/{role_id}/permissions",
        json={"permission_codes": [*codes, "gallery:write"]},
    )

    assert response.status_code == 200, response.text
    updated_codes = {p["code"] for p in response.json()["permissions"]}
    assert "gallery:write" in updated_codes


async def test_padre_cannot_update_role_permissions(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.put("/api/v1/roles/1/permissions", json={"permission_codes": []})

    assert response.status_code == 403


async def test_update_role_permissions_rejects_unknown_code(client: AsyncClient) -> None:
    await _as_director(client)
    role_id, codes = await _get_role_id(client, "DOCENTE")

    response = await client.put(
        f"/api/v1/roles/{role_id}/permissions",
        json={"permission_codes": [*codes, "no-existe:tal-permiso"]},
    )

    assert response.status_code == 400


async def test_cannot_remove_last_users_manage_permission(client: AsyncClient) -> None:
    await _as_director(client)
    role_id, codes = await _get_role_id(client, "DIRECTOR")
    assert "users:manage" in codes

    response = await client.put(
        f"/api/v1/roles/{role_id}/permissions",
        json={"permission_codes": [c for c in codes if c != "users:manage"]},
    )

    assert response.status_code == 400

    _, codes_after = await _get_role_id(client, "DIRECTOR")
    assert "users:manage" in codes_after


async def test_role_permissions_update_recorded_in_audit_log(client: AsyncClient) -> None:
    await _as_director(client)
    role_id, codes = await _get_role_id(client, "DOCENTE")

    update_response = await client.put(
        f"/api/v1/roles/{role_id}/permissions",
        json={"permission_codes": [*codes, "gallery:write"]},
    )
    assert update_response.status_code == 200, update_response.text

    log_response = await client.get(
        "/api/v1/audit-logs",
        params={"action": "role_permissions_updated", "page_size": 200},
    )

    assert log_response.status_code == 200
    entries = log_response.json()["items"]
    assert any(e["resource_type"] == "role" and e["resource_id"] == role_id for e in entries)


async def test_list_roles_only_shows_own_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await _as_director(client)
    happy_face_role_ids = {r["id"] for r in (await client.get("/api/v1/roles")).json()}

    await _signup_and_login_second_institution(client, caplog)
    response = await client.get("/api/v1/roles")

    assert response.status_code == 200
    other_role_ids = {r["id"] for r in response.json()}
    assert other_role_ids.isdisjoint(happy_face_role_ids)
    assert {r["name"] for r in response.json()} == {"DIRECTOR", "PADRE", "DOCENTE", "ESTUDIANTE"}


async def test_director_cannot_edit_role_of_another_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await _as_director(client)
    happy_face_role_id, happy_face_codes = await _get_role_id(client, "DOCENTE")

    await _signup_and_login_second_institution(client, caplog)

    response = await client.put(
        f"/api/v1/roles/{happy_face_role_id}/permissions",
        json={"permission_codes": [*happy_face_codes, "gallery:write"]},
    )

    assert response.status_code == 404
