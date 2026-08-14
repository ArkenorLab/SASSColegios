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
        "/api/v1/grades", json={"name": f"Grado-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]

    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year["id"], "name": "A", "capacity": 10},
    )
    return year, course_response.json()["id"]


async def _create_student(client: AsyncClient) -> int:
    response = await client.post(
        "/api/v1/students",
        json={
            "first_name": "Valentina",
            "last_name": "Ríos",
            "birth_date": "2019-03-10",
            "sex": "F",
        },
    )
    return response.json()["id"]


async def _create_enrollment(
    client: AsyncClient, *, student_id: int, year_id: int, course_id: int
) -> int:
    response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    return response.json()["id"]


async def test_director_can_list_certificate_for_matriculado_year(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    enrollment_id = await _create_enrollment(
        client, student_id=student_id, year_id=year["id"], course_id=course_id
    )

    status_response = await client.post(
        f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "MATRICULADO"}
    )
    assert status_response.status_code == 200

    response = await client.get(f"/api/v1/students/{student_id}/certificates")

    assert response.status_code == 200
    periods = response.json()
    assert len(periods) == 1
    assert periods[0]["academic_year_id"] == year["id"]
    assert periods[0]["year"] == year["year"]
    assert periods[0]["status"] == "MATRICULADO"
    assert periods[0]["start_date"] == year["start_date"]
    assert periods[0]["end_date"] == year["end_date"]


async def test_certificate_excludes_pre_matricula(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    await _create_enrollment(client, student_id=student_id, year_id=year["id"], course_id=course_id)

    response = await client.get(f"/api/v1/students/{student_id}/certificates")

    assert response.status_code == 200
    assert response.json() == []


async def test_certificate_available_for_retirado_year(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    enrollment_id = await _create_enrollment(
        client, student_id=student_id, year_id=year["id"], course_id=course_id
    )

    await client.post(f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "MATRICULADO"})
    retire_response = await client.post(
        f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "RETIRADO"}
    )
    assert retire_response.status_code == 200

    response = await client.get(f"/api/v1/students/{student_id}/certificates")

    assert response.status_code == 200
    periods = response.json()
    assert len(periods) == 1
    assert periods[0]["status"] == "RETIRADO"


async def test_padre_cannot_list_certificates_of_unrelated_student(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    enrollment_id = await _create_enrollment(
        client, student_id=student_id, year_id=year["id"], course_id=course_id
    )
    await client.post(f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "MATRICULADO"})

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get(f"/api/v1/students/{student_id}/certificates")

    assert response.status_code == 404


async def test_download_certificate_returns_pdf(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    enrollment_id = await _create_enrollment(
        client, student_id=student_id, year_id=year["id"], course_id=course_id
    )
    await client.post(f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "MATRICULADO"})

    url_response = await client.get(
        f"/api/v1/students/{student_id}/certificates/{year['id']}/download-url"
    )
    assert url_response.status_code == 200
    download_path = url_response.json()["url"]

    download_response = await client.get(download_path)

    assert download_response.status_code == 200
    assert download_response.headers["content-type"] == "application/pdf"
    assert download_response.content.startswith(b"%PDF")


async def test_download_url_rejects_ineligible_year(client: AsyncClient) -> None:
    await _as_director(client)
    year, course_id = await _setup_year_grade_course(client)
    student_id = await _create_student(client)
    await _create_enrollment(client, student_id=student_id, year_id=year["id"], course_id=course_id)

    response = await client.get(
        f"/api/v1/students/{student_id}/certificates/{year['id']}/download-url"
    )

    assert response.status_code == 404


async def test_invalid_certificate_token_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/certificates/download/not-a-real-token")

    assert response.status_code == 404
