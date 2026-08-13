import logging
import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _setup_year_grade_course(client: AsyncClient) -> tuple[int, int]:
    year = 5000 + secrets.randbelow(2000)
    year_response = await client.post(
        "/api/v1/academic-years",
        json={"year": year, "start_date": f"{year}-01-15", "end_date": f"{year}-11-30"},
    )
    year_id = year_response.json()["id"]

    grade_response = await client.post(
        "/api/v1/grades", json={"name": f"Grado-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]

    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
    )
    course_id = course_response.json()["id"]

    return year_id, course_id


async def _create_student(client: AsyncClient) -> int:
    response = await client.post(
        "/api/v1/students",
        json={
            "first_name": "Emma",
            "last_name": "Castro",
            "birth_date": "2020-02-02",
            "sex": "F",
        },
    )
    return response.json()["id"]


async def test_create_enrollment_starts_as_pre_matricula(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    year_id, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)

    response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "PRE_MATRICULA"


async def test_duplicate_enrollment_same_year_returns_409(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    year_id, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)

    payload = {"student_id": student_id, "academic_year_id": year_id, "course_id": course_id}
    first = await client.post("/api/v1/enrollments", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/enrollments", json=payload)
    assert second.status_code == 409


async def test_course_from_different_year_is_rejected(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    year_id, course_id = await _setup_year_grade_course(client)
    other_year_id, _ = await _setup_year_grade_course(client)
    student_id = await _create_student(client)

    response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": other_year_id, "course_id": course_id},
    )

    assert response.status_code == 409


async def test_confirming_enrollment_advances_student_status(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    year_id, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)

    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    enrollment_id = enrollment_response.json()["id"]

    status_response = await client.post(
        f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "MATRICULADO"}
    )
    assert status_response.status_code == 200
    assert status_response.json()["enrolled_at"] is not None

    student_response = await client.get(f"/api/v1/students/{student_id}")
    assert student_response.json()["status"] == "MATRICULADO"


async def test_invalid_enrollment_transition_is_rejected(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    year_id, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)

    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    enrollment_id = enrollment_response.json()["id"]

    response = await client.post(
        f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "RETIRADO"}
    )

    assert response.status_code == 400


async def test_enrollment_creates_document_checklist(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    await client.post("/api/v1/document-types", json={"name": f"Doc-{secrets.token_hex(4)}"})
    year_id, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)

    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    enrollment_id = enrollment_response.json()["id"]

    documents_response = await client.get(f"/api/v1/enrollments/{enrollment_id}/documents")
    documents = documents_response.json()
    assert len(documents) >= 1
    assert all(d["status"] == "PENDIENTE" for d in documents)

    doc_type_id = documents[0]["document_type"]["id"]
    update_response = await client.post(
        f"/api/v1/enrollments/{enrollment_id}/documents/{doc_type_id}/status",
        json={"status": "SUBIDO"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["uploaded_at"] is not None


async def test_padre_sees_only_their_child_enrollment(client: AsyncClient, caplog) -> None:
    caplog.set_level(logging.INFO)

    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")
    year_id, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    enrollment_id = enrollment_response.json()["id"]

    other_student_id = await _create_student(client)
    other_year_id, other_course_id = await _setup_year_grade_course(client)
    other_enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={
            "student_id": other_student_id,
            "academic_year_id": other_year_id,
            "course_id": other_course_id,
        },
    )
    other_enrollment_id = other_enrollment_response.json()["id"]

    guardian_email = f"madre-{secrets.token_hex(5)}@example.internal"
    guardian_response = await client.post(
        "/api/v1/guardians",
        json={
            "first_name": "Rosa",
            "last_name": "Peña",
            "doc_type": "CC",
            "doc_number": f"G{secrets.token_hex(5)}",
            "email": guardian_email,
        },
    )
    guardian_id = guardian_response.json()["id"]
    await client.post(
        f"/api/v1/students/{student_id}/guardians",
        json={"guardian_id": guardian_id, "relationship_type": "MADRE"},
    )
    await client.post(f"/api/v1/guardians/{guardian_id}/create-account")

    token_line = next(line for line in caplog.text.splitlines() if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-account", json={"token": token, "password": "ClaveMadre123!"}
    )

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": guardian_email, "password": "ClaveMadre123!"}
    )
    assert login_response.status_code == 200

    history_response = await client.get(f"/api/v1/students/{student_id}/enrollments")
    assert len(history_response.json()) == 1

    own_enrollment_response = await client.get(f"/api/v1/enrollments/{enrollment_id}")
    assert own_enrollment_response.status_code == 200

    other_enrollment_response = await client.get(f"/api/v1/enrollments/{other_enrollment_id}")
    assert other_enrollment_response.status_code == 404
