import logging
import secrets

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import session as db_session
from app.db.models import Album, Event, Role, Student
from app.db.session import AsyncSessionLocal
from app.repositories import institutions as institutions_repo
from app.repositories import roles as roles_repo
from app.repositories import users as users_repo
from app.services.authorization import (
    role_has_permission,
    user_can_grade,
    user_can_view_album,
    user_can_view_event,
    user_can_view_student,
)
from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _get_seed_role(session: AsyncSession, name: str) -> Role:
    """Roles son por institución (Fase 25) — este archivo no pasa por el

    fixture `client` (usa `AsyncSessionLocal` directo contra la base de dev
    ya sembrada), así que hay que resolver primero la institución semilla
    ("happy-face") en vez de asumir que el nombre del rol es único.
    """
    institution = await institutions_repo.get_by_slug(session, "happy-face")
    assert institution is not None
    role = await roles_repo.get_by_name(session, name, institution.id)
    assert role is not None
    return role


async def _signup_second_institution_director(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> int:
    """Da de alta una segunda institución real (nunca reusa "happy-face") y

    devuelve el `id` de su Director recién activado, dejando al `client`
    logueado como esa cuenta — mismo patrón que
    `test_institutions._signup_and_login_second_institution`, pero sin
    necesitar el slug de vuelta.
    """
    caplog.set_level(logging.INFO)
    slug = f"colegio-iso-{secrets.token_hex(4)}"
    email = f"director-{slug}@example.internal"
    signup_response = await client.post(
        "/api/v1/institutions/signup",
        json={
            "institution_name": "Colegio de Aislamiento",
            "slug": slug,
            "institution_type": "COLEGIO",
            "director_email": email,
        },
    )
    assert signup_response.status_code == 201, signup_response.text
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    activate_response = await client.post(
        "/api/v1/auth/activate-staff-account",
        json={"token": token, "password": "ClaveAislamiento123!"},
    )
    assert activate_response.status_code == 200, activate_response.text
    login_response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "ClaveAislamiento123!"}
    )
    assert login_response.status_code == 200, login_response.text
    return login_response.json()["id"]


async def test_director_has_users_manage_permission() -> None:
    async with AsyncSessionLocal() as session:
        role = await _get_seed_role(session, "DIRECTOR")

        assert await role_has_permission(session, role.id, "users:manage") is True


async def test_padre_does_not_have_users_manage_permission() -> None:
    async with AsyncSessionLocal() as session:
        role = await _get_seed_role(session, "PADRE")

        assert await role_has_permission(session, role.id, "users:manage") is False


async def test_unknown_permission_code_returns_false() -> None:
    async with AsyncSessionLocal() as session:
        role = await _get_seed_role(session, "DIRECTOR")

        assert await role_has_permission(session, role.id, "no:such:permission") is False


# Hardening de Fase 26: las primitivas anti-IDOR ya no confían en que el
# caller haya resuelto el recurso filtrado por institución — verifican
# `institution_id` ellas mismas. Estos tests llaman a las funciones
# DIRECTAMENTE con un actor de una institución y un recurso de otra, sin
# pasar por ningún endpoint (que ya filtraba bien antes de esta fase) —
# es la única forma de probar el guardrail interno en vez de reconfirmar
# lo que test_students.py/test_events.py/test_gallery.py ya cubren.


async def test_user_can_view_student_rejects_cross_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    director_a = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director_a, "Pass1234!")
    create_response = await client.post(
        "/api/v1/students",
        json={
            "first_name": "Ana",
            "last_name": "Gómez",
            "doc_type": "RC",
            "doc_number": None,
            "birth_date": "2022-03-10",
            "sex": "F",
        },
    )
    assert create_response.status_code == 201, create_response.text
    student_id = create_response.json()["id"]

    director_b_id = await _signup_second_institution_director(client, caplog)

    async with db_session.AsyncSessionLocal() as session:
        student = await session.get(Student, student_id)
        assert student is not None
        director_b = await users_repo.get_by_id_with_role(session, director_b_id)
        assert director_b is not None

        # Antes de la Fase 26 esto devolvía True: la función solo miraba el
        # rol (DIRECTOR ve "cualquier" estudiante), nunca la institución.
        assert await user_can_view_student(session, director_b, student) is False


async def test_user_can_view_event_rejects_cross_institution_even_if_public(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    director_a = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director_a, "Pass1234!")
    create_response = await client.post(
        "/api/v1/events",
        json={"title": "Día de la familia", "event_date": "2026-10-15", "visibility": "PUBLICO"},
    )
    assert create_response.status_code == 201, create_response.text
    event_id = create_response.json()["id"]

    director_b_id = await _signup_second_institution_director(client, caplog)

    async with db_session.AsyncSessionLocal() as session:
        event = await session.get(Event, event_id)
        assert event is not None
        director_b = await users_repo.get_by_id_with_role(session, director_b_id)
        assert director_b is not None

        # `PUBLICO` significa "cualquiera de la institución", no "cualquiera
        # de cualquier institución" — antes de la Fase 26 esto devolvía True.
        assert await user_can_view_event(session, director_b, event) is False


async def test_user_can_view_album_rejects_cross_institution_even_if_public(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    director_a = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director_a, "Pass1234!")
    create_response = await client.post(
        "/api/v1/albums", json={"name": "Público", "privacy": "PUBLICO"}
    )
    assert create_response.status_code == 201, create_response.text
    album_id = create_response.json()["id"]

    director_b_id = await _signup_second_institution_director(client, caplog)

    async with db_session.AsyncSessionLocal() as session:
        album = await session.get(Album, album_id)
        assert album is not None
        director_b = await users_repo.get_by_id_with_role(session, director_b_id)
        assert director_b is not None

        assert await user_can_view_album(session, director_b, album) is False


async def test_user_can_grade_rejects_cross_institution(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    director_a = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director_a, "Pass1234!")

    year = await create_academic_year(client)
    grade_response = await client.post(
        "/api/v1/grades", json={"name": f"Grado-auth-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]
    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year["id"], "name": "A", "capacity": 10},
    )
    course_id = course_response.json()["id"]
    subject_response = await client.post(
        "/api/v1/subjects", json={"name": f"Materia-auth-{secrets.token_hex(4)}"}
    )
    assert subject_response.status_code == 201, subject_response.text
    subject_id = subject_response.json()["id"]

    director_b_id = await _signup_second_institution_director(client, caplog)

    async with db_session.AsyncSessionLocal() as session:
        director_b = await users_repo.get_by_id_with_role(session, director_b_id)
        assert director_b is not None

        # Antes de este chequeo `institution_id` esto habría devuelto True:
        # DIRECTOR califica "cualquier" curso+materia, sin filtrar por
        # institución (mismo bug que el resto de las primitivas de arriba).
        assert (
            await user_can_grade(session, director_b, course_id=course_id, subject_id=subject_id)
            is False
        )
