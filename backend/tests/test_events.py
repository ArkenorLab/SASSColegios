import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _setup_year_and_course(client: AsyncClient) -> tuple[int, int]:
    year_id = (await create_academic_year(client))["id"]
    grade_response = await client.post(
        "/api/v1/grades", json={"name": f"Grado-evt-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]
    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
    )
    return year_id, course_response.json()["id"]


async def _enroll_new_student(client: AsyncClient, year_id: int, course_id: int) -> int:
    student_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Nico", "last_name": "Tobar", "birth_date": "2021-01-01", "sex": "M"},
    )
    student_id = student_response.json()["id"]
    await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    return student_id


async def _create_and_activate_guardian(
    client: AsyncClient, caplog: pytest.LogCaptureFixture, *, student_id: int
) -> str:
    """Crea un acudiente, lo vincula a `student_id` y activa su cuenta

    extrayendo el token del "envío de correo" de desarrollo — mismo patrón
    que `test_enrollments.py::test_padre_sees_only_their_child_enrollment`.
    Devuelve el email ya activado (contraseña fija "ClavePadre123!").
    """
    guardian_email = f"padre-evt-{secrets.token_hex(5)}@example.internal"
    guardian_response = await client.post(
        "/api/v1/guardians",
        json={
            "first_name": "Lucas",
            "last_name": "Tobar",
            "doc_type": "CC",
            "doc_number": f"E{secrets.token_hex(5)}",
            "email": guardian_email,
        },
    )
    guardian_id = guardian_response.json()["id"]
    await client.post(
        f"/api/v1/students/{student_id}/guardians",
        json={"guardian_id": guardian_id, "relationship_type": "PADRE"},
    )
    await client.post(f"/api/v1/guardians/{guardian_id}/create-account")

    token_line = next(line for line in caplog.text.splitlines() if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-account", json={"token": token, "password": "ClavePadre123!"}
    )
    return guardian_email


async def test_padre_cannot_create_event(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/events",
        json={"title": "Reunión", "event_date": "2026-09-01", "visibility": "SOLO_PADRES"},
    )

    assert response.status_code == 403


async def test_create_event_requires_course_ids_for_scoped_visibility(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.post(
        "/api/v1/events",
        json={
            "title": "Salida grado Jardín",
            "event_date": "2026-09-01",
            "visibility": "CURSOS_ESPECIFICOS",
        },
    )

    assert response.status_code == 422


async def test_create_and_get_event(client: AsyncClient) -> None:
    await _as_director(client)

    create_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Día de la familia",
            "description": "Actividad para todas las familias",
            "event_date": "2026-10-15",
            "visibility": "SOLO_PADRES",
        },
    )
    assert create_response.status_code == 201
    event_id = create_response.json()["id"]
    assert create_response.json()["status"] == "PROGRAMADO"

    get_response = await client.get(f"/api/v1/events/{event_id}")
    assert get_response.status_code == 200
    assert get_response.json()["title"] == "Día de la familia"


async def test_invalid_status_transition_is_rejected(client: AsyncClient) -> None:
    await _as_director(client)
    create_response = await client.post(
        "/api/v1/events",
        json={"title": "Evento X", "event_date": "2026-10-15", "visibility": "PUBLICO"},
    )
    event_id = create_response.json()["id"]

    await client.post(f"/api/v1/events/{event_id}/status", json={"status": "CANCELADO"})

    response = await client.post(f"/api/v1/events/{event_id}/status", json={"status": "PROGRAMADO"})

    assert response.status_code == 400


async def test_padre_without_guardian_sees_only_public_events(client: AsyncClient) -> None:
    await _as_director(client)
    public_response = await client.post(
        "/api/v1/events",
        json={"title": "Evento público", "event_date": "2026-11-01", "visibility": "PUBLICO"},
    )
    public_id = public_response.json()["id"]
    solo_padres_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Evento solo padres",
            "event_date": "2026-11-02",
            "visibility": "SOLO_PADRES",
        },
    )
    solo_padres_id = solo_padres_response.json()["id"]

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    list_response = await client.get("/api/v1/events")
    ids = {e["id"] for e in list_response.json()}
    assert public_id in ids
    assert solo_padres_id not in ids

    assert (await client.get(f"/api/v1/events/{public_id}")).status_code == 200
    assert (await client.get(f"/api/v1/events/{solo_padres_id}")).status_code == 404


async def test_event_scoped_to_courses_only_visible_to_linked_padre(client: AsyncClient) -> None:
    await _as_director(client)
    _, course_id = await _setup_year_and_course(client)

    scoped_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Salida de curso",
            "event_date": "2026-11-05",
            "visibility": "CURSOS_ESPECIFICOS",
            "course_ids": [course_id],
        },
    )
    scoped_id = scoped_response.json()["id"]

    unrelated_padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, unrelated_padre, "Pass1234!")
    assert (await client.get(f"/api/v1/events/{scoped_id}")).status_code == 404
    ids = {e["id"] for e in (await client.get("/api/v1/events")).json()}
    assert scoped_id not in ids


async def test_linked_padre_sees_solo_padres_and_own_course_events(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    await _as_director(client)
    year_id, course_id = await _setup_year_and_course(client)
    _, other_course_id = await _setup_year_and_course(client)
    student_id = await _enroll_new_student(client, year_id, course_id)
    guardian_email = await _create_and_activate_guardian(client, caplog, student_id=student_id)

    solo_padres_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Reunión general",
            "event_date": "2026-11-10",
            "visibility": "SOLO_PADRES",
        },
    )
    solo_padres_id = solo_padres_response.json()["id"]
    own_course_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Salida de mi curso",
            "event_date": "2026-11-11",
            "visibility": "CURSOS_ESPECIFICOS",
            "course_ids": [course_id],
        },
    )
    own_course_id = own_course_response.json()["id"]
    other_course_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Salida de otro curso",
            "event_date": "2026-11-12",
            "visibility": "CURSOS_ESPECIFICOS",
            "course_ids": [other_course_id],
        },
    )
    other_course_event_id = other_course_response.json()["id"]

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": guardian_email, "password": "ClavePadre123!"}
    )
    assert login_response.status_code == 200

    ids = {e["id"] for e in (await client.get("/api/v1/events")).json()}
    assert solo_padres_id in ids
    assert own_course_id in ids
    assert other_course_event_id not in ids

    assert (await client.get(f"/api/v1/events/{solo_padres_id}")).status_code == 200
    assert (await client.get(f"/api/v1/events/{own_course_id}")).status_code == 200
    assert (await client.get(f"/api/v1/events/{other_course_event_id}")).status_code == 404
