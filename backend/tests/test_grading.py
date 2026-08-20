import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _setup_year_grade_course(client: AsyncClient) -> tuple[dict, int]:
    year = await create_academic_year(client)

    grade_response = await client.post(
        "/api/v1/grades", json={"name": f"Grado-cal-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]

    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year["id"], "name": "A", "capacity": 10},
    )
    return year, course_response.json()["id"]


async def _create_period(client: AsyncClient, year_id: int) -> int:
    response = await client.post(
        f"/api/v1/academic-years/{year_id}/periods",
        json={
            "name": "Periodo 1",
            "order": 1,
            "start_date": "2026-01-01",
            "end_date": "2026-03-31",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _create_subject(client: AsyncClient, name: str | None = None) -> int:
    response = await client.post(
        "/api/v1/subjects", json={"name": name or f"Materia-{secrets.token_hex(4)}"}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _create_student(client: AsyncClient, first_name: str = "Valentina") -> int:
    response = await client.post(
        "/api/v1/students",
        json={
            "first_name": first_name,
            "last_name": "Ríos",
            "birth_date": "2019-03-10",
            "sex": "F",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _create_enrollment(
    client: AsyncClient, *, student_id: int, year_id: int, course_id: int
) -> int:
    response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _assign_teacher(
    client: AsyncClient, *, course_id: int, subject_id: int, teacher_user_id: int
) -> dict:
    response = await client.post(
        "/api/v1/teacher-assignments",
        json={"course_id": course_id, "subject_id": subject_id, "teacher_user_id": teacher_user_id},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_director_can_create_and_list_subjects(client: AsyncClient) -> None:
    await _as_director(client)

    name = f"Materia-{secrets.token_hex(4)}"
    create_response = await client.post("/api/v1/subjects", json={"name": name})
    assert create_response.status_code == 201
    assert create_response.json()["name"] == name
    assert create_response.json()["active"] is True

    list_response = await client.get("/api/v1/subjects")
    assert list_response.status_code == 200
    assert any(s["name"] == name for s in list_response.json())


async def test_duplicate_subject_name_rejected(client: AsyncClient) -> None:
    await _as_director(client)
    name = f"Materia-{secrets.token_hex(4)}"
    await client.post("/api/v1/subjects", json={"name": name})

    response = await client.post("/api/v1/subjects", json={"name": name})

    assert response.status_code == 409


async def test_director_can_assign_teacher_and_it_is_idempotent(client: AsyncClient) -> None:
    await _as_director(client)
    _, course_id = await _setup_year_grade_course(client)
    subject_id = await _create_subject(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")

    first = await _assign_teacher(
        client, course_id=course_id, subject_id=subject_id, teacher_user_id=docente.id
    )
    second = await _assign_teacher(
        client, course_id=course_id, subject_id=subject_id, teacher_user_id=docente.id
    )

    assert first["id"] == second["id"]
    assert first["subject_name"]


async def test_director_can_list_all_assignments_scoped_to_own_institution(
    client: AsyncClient,
) -> None:
    await _as_director(client)
    _, course_id = await _setup_year_grade_course(client)
    subject_id = await _create_subject(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await _assign_teacher(
        client, course_id=course_id, subject_id=subject_id, teacher_user_id=docente.id
    )

    response = await client.get("/api/v1/teacher-assignments", params={"course_id": course_id})

    assert response.status_code == 200
    items = response.json()
    assert len(items) == 1
    assert items[0]["teacher_email"] == docente.email
    assert items[0]["subject_id"] == subject_id


async def test_assign_teacher_rejects_non_docente_role(client: AsyncClient) -> None:
    await _as_director(client)
    _, course_id = await _setup_year_grade_course(client)
    subject_id = await _create_subject(client)
    padre = await create_user(password="Pass1234!", role_name="PADRE")

    response = await client.post(
        "/api/v1/teacher-assignments",
        json={"course_id": course_id, "subject_id": subject_id, "teacher_user_id": padre.id},
    )

    assert response.status_code == 400


async def test_docente_lists_own_assignments(client: AsyncClient) -> None:
    await _as_director(client)
    _, course_id = await _setup_year_grade_course(client)
    subject_id = await _create_subject(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await _assign_teacher(
        client, course_id=course_id, subject_id=subject_id, teacher_user_id=docente.id
    )

    await login(client, docente, "Pass1234!")
    response = await client.get("/api/v1/teacher-assignments/me")

    assert response.status_code == 200
    assignments = response.json()
    assert len(assignments) == 1
    assert assignments[0]["course_id"] == course_id
    assert assignments[0]["subject_id"] == subject_id


async def test_docente_can_grade_own_assignment_and_see_roster(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    period_id = await _create_period(client, year["id"])
    subject_id = await _create_subject(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await _assign_teacher(
        client, course_id=course_id, subject_id=subject_id, teacher_user_id=docente.id
    )
    student_id = await _create_student(client)
    await _create_enrollment(client, student_id=student_id, year_id=year["id"], course_id=course_id)

    await login(client, docente, "Pass1234!")

    roster_before = await client.get(
        f"/api/v1/courses/{course_id}/subjects/{subject_id}/roster",
        params={"academic_period_id": period_id},
    )
    assert roster_before.status_code == 200
    entries = roster_before.json()
    assert len(entries) == 1
    assert entries[0]["student_id"] == student_id
    assert entries[0]["score"] is None

    score_response = await client.post(
        "/api/v1/scores",
        json={
            "student_id": student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "85.50",
            "comments": "Buen trabajo",
        },
    )
    assert score_response.status_code == 201, score_response.text
    body = score_response.json()
    assert body["course_id"] == course_id
    assert body["value"] == "85.50"

    roster_after = await client.get(
        f"/api/v1/courses/{course_id}/subjects/{subject_id}/roster",
        params={"academic_period_id": period_id},
    )
    assert roster_after.json()[0]["score"]["value"] == "85.50"

    update_response = await client.post(
        "/api/v1/scores",
        json={
            "student_id": student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "90.00",
        },
    )
    assert update_response.status_code == 201
    assert update_response.json()["id"] == body["id"]
    assert update_response.json()["value"] == "90.00"


async def test_docente_cannot_grade_unassigned_combination(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    period_id = await _create_period(client, year["id"])
    subject_id = await _create_subject(client)
    student_id = await _create_student(client)
    await _create_enrollment(client, student_id=student_id, year_id=year["id"], course_id=course_id)

    unassigned_docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await login(client, unassigned_docente, "Pass1234!")

    roster_response = await client.get(
        f"/api/v1/courses/{course_id}/subjects/{subject_id}/roster",
        params={"academic_period_id": period_id},
    )
    assert roster_response.status_code == 403

    score_response = await client.post(
        "/api/v1/scores",
        json={
            "student_id": student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "70.00",
        },
    )
    assert score_response.status_code == 403


async def test_score_rejects_student_without_enrollment_for_period(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    period_id = await _create_period(client, year["id"])
    subject_id = await _create_subject(client)
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await _assign_teacher(
        client, course_id=course_id, subject_id=subject_id, teacher_user_id=docente.id
    )
    student_id = await _create_student(client)
    # A propósito, nunca se matricula al estudiante en este año académico.

    await login(client, docente, "Pass1234!")
    response = await client.post(
        "/api/v1/scores",
        json={
            "student_id": student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "70.00",
        },
    )

    assert response.status_code == 400


async def test_director_can_grade_any_assignment_in_own_institution(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    period_id = await _create_period(client, year["id"])
    subject_id = await _create_subject(client)
    student_id = await _create_student(client)
    await _create_enrollment(client, student_id=student_id, year_id=year["id"], course_id=course_id)
    # Nunca se asigna un Docente — el Director califica directamente.

    response = await client.post(
        "/api/v1/scores",
        json={
            "student_id": student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "100.00",
        },
    )

    assert response.status_code == 201


async def test_padre_can_see_own_child_scores_but_not_unrelated_child(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    period_id = await _create_period(client, year["id"])
    subject_id = await _create_subject(client)

    own_student_id = await _create_student(client, first_name="Hijo")
    await _create_enrollment(
        client, student_id=own_student_id, year_id=year["id"], course_id=course_id
    )
    await client.post(
        "/api/v1/scores",
        json={
            "student_id": own_student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "95.00",
        },
    )

    other_student_id = await _create_student(client, first_name="Otro")
    await _create_enrollment(
        client, student_id=other_student_id, year_id=year["id"], course_id=course_id
    )
    await client.post(
        "/api/v1/scores",
        json={
            "student_id": other_student_id,
            "subject_id": subject_id,
            "academic_period_id": period_id,
            "value": "60.00",
        },
    )

    # Cuenta de acudiente real, activada por su propio token (no
    # `create_user`, que crearía un `User` sin `Guardian` vinculado —
    # `user_can_view_student` exige ese vínculo real, ver `test_guardians.py`).
    guardian_email = f"madre-{secrets.token_hex(5)}@example.internal"
    guardian_response = await client.post(
        "/api/v1/guardians",
        json={
            "first_name": "Carla",
            "last_name": "Ríos",
            "doc_type": "CC",
            "doc_number": f"CAL{secrets.token_hex(4)}",
            "email": guardian_email,
        },
    )
    assert guardian_response.status_code == 201
    guardian_id = guardian_response.json()["id"]
    link_response = await client.post(
        f"/api/v1/students/{own_student_id}/guardians",
        json={
            "guardian_id": guardian_id,
            "relationship_type": "MADRE",
            "is_primary_contact": True,
            "financial_responsible": True,
        },
    )
    assert link_response.status_code == 201

    create_account_response = await client.post(f"/api/v1/guardians/{guardian_id}/create-account")
    assert create_account_response.status_code == 200
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    activate_response = await client.post(
        "/api/v1/auth/activate-account", json={"token": token, "password": "ClaveMadre123!"}
    )
    assert activate_response.status_code == 200

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": guardian_email, "password": "ClaveMadre123!"},
    )
    assert login_response.status_code == 200

    own_response = await client.get(f"/api/v1/students/{own_student_id}/scores")
    assert own_response.status_code == 200
    assert own_response.json()[0]["value"] == "95.00"
    assert own_response.json()[0]["subject_name"]

    unrelated_response = await client.get(f"/api/v1/students/{other_student_id}/scores")
    assert unrelated_response.status_code == 404
