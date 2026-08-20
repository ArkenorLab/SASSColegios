import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _signup_and_login_second_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> str:
    """Da de alta una segunda institución y deja al cliente logueado como su

    Director — mismo patrón que `tests/test_roles.py`, usado acá para probar
    que `institution_signup_requested` (evento sin `user_id`, ver Fase 25)
    no se filtra cross-tenant. Devuelve el slug para poder identificar el
    evento propio en el log.
    """
    caplog.set_level(logging.INFO)
    slug = f"colegio-audit-{secrets.token_hex(4)}"
    email = f"director-{slug}@example.internal"
    signup_response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Colegio de Auditoria",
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


async def test_institution_signup_not_visible_to_other_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """`institution_signup_requested` no tiene `user_id` (nadie se ha

    autenticado todavía) — antes de la Fase 25 esto lo hacía visible para
    CUALQUIER institución (ver auditoría de seguridad). Confirma que Happy
    Face ya no lo ve, y que la institución nueva sí ve el suyo propio.
    """
    await _as_director(client)
    await _signup_and_login_second_institution(client, caplog)

    own_log_response = await client.get(
        "/api/v1/audit-logs",
        params={"action": "institution_signup_requested", "page_size": 200},
    )
    assert own_log_response.status_code == 200
    own_entries = own_log_response.json()["items"]
    assert len(own_entries) == 1

    await _as_director(client)
    happy_face_log_response = await client.get(
        "/api/v1/audit-logs",
        params={"action": "institution_signup_requested", "page_size": 200},
    )
    assert happy_face_log_response.status_code == 200
    happy_face_entries = happy_face_log_response.json()["items"]
    assert all(e["resource_id"] != own_entries[0]["resource_id"] for e in happy_face_entries)


async def test_audit_log_pagination_meta(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.get("/api/v1/audit-logs", params={"page": 1, "page_size": 5})

    assert response.status_code == 200
    meta = response.json()["meta"]
    assert meta["page"] == 1
    assert meta["page_size"] == 5
    assert len(response.json()["items"]) <= 5
