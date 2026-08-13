import pytest
from httpx import AsyncClient

from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _setup_student_year_period(client: AsyncClient) -> tuple[int, int, int]:
    student_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Tomás", "last_name": "Vidal", "birth_date": "2020-06-01", "sex": "M"},
    )
    student_id = student_response.json()["id"]

    year = await create_academic_year(client)
    year_id = year["id"]

    period_response = await client.post(
        f"/api/v1/academic-years/{year_id}/periods",
        json={
            "name": "Periodo 1",
            "order": 1,
            "start_date": year["start_date"],
            "end_date": year["end_date"],
        },
    )
    period_id = period_response.json()["id"]

    return student_id, year_id, period_id


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


def _fake_pdf(marker: bytes = b"contenido") -> bytes:
    return b"%PDF-1.4\n" + marker


async def test_padre_cannot_upload_report(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/reports",
        data={"student_id": "1", "academic_year_id": "1", "academic_period_id": "1"},
        files={"file": ("boletin.pdf", _fake_pdf(), "application/pdf")},
    )

    assert response.status_code == 403


async def test_upload_report_starts_at_version_one(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, year_id, period_id = await _setup_student_year_period(client)

    response = await client.post(
        "/api/v1/reports",
        data={
            "student_id": str(student_id),
            "academic_year_id": str(year_id),
            "academic_period_id": str(period_id),
        },
        files={"file": ("boletin.pdf", _fake_pdf(), "application/pdf")},
    )

    assert response.status_code == 201
    assert response.json()["version"] == 1


async def test_reuploading_creates_new_version_not_overwrite(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, year_id, period_id = await _setup_student_year_period(client)

    payload = {
        "student_id": str(student_id),
        "academic_year_id": str(year_id),
        "academic_period_id": str(period_id),
    }
    first = await client.post(
        "/api/v1/reports",
        data=payload,
        files={"file": ("v1.pdf", _fake_pdf(b"primero"), "application/pdf")},
    )
    second = await client.post(
        "/api/v1/reports",
        data=payload,
        files={"file": ("v2.pdf", _fake_pdf(b"segundo"), "application/pdf")},
    )

    assert first.json()["version"] == 1
    assert second.json()["version"] == 2

    history_response = await client.get(f"/api/v1/students/{student_id}/reports")
    versions = sorted(r["version"] for r in history_response.json())
    assert versions == [1, 2]


async def test_rejects_invalid_file_content(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, year_id, period_id = await _setup_student_year_period(client)

    response = await client.post(
        "/api/v1/reports",
        data={
            "student_id": str(student_id),
            "academic_year_id": str(year_id),
            "academic_period_id": str(period_id),
        },
        files={"file": ("nota.txt", b"esto no es un pdf de verdad", "application/pdf")},
    )

    assert response.status_code == 400


async def test_download_url_roundtrip_returns_uploaded_content(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, year_id, period_id = await _setup_student_year_period(client)
    content = _fake_pdf(b"contenido-unico-de-la-prueba")

    upload_response = await client.post(
        "/api/v1/reports",
        data={
            "student_id": str(student_id),
            "academic_year_id": str(year_id),
            "academic_period_id": str(period_id),
        },
        files={"file": ("boletin.pdf", content, "application/pdf")},
    )
    report_id = upload_response.json()["id"]

    url_response = await client.get(f"/api/v1/reports/{report_id}/download-url")
    assert url_response.status_code == 200
    download_path = url_response.json()["url"]

    download_response = await client.get(download_path)
    assert download_response.status_code == 200
    assert download_response.content == content
    assert download_response.headers["content-type"] == "application/pdf"


async def test_invalid_download_token_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/reports/download/not-a-real-token")

    assert response.status_code == 404


async def test_padre_cannot_get_download_url_for_unrelated_student(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, year_id, period_id = await _setup_student_year_period(client)
    upload_response = await client.post(
        "/api/v1/reports",
        data={
            "student_id": str(student_id),
            "academic_year_id": str(year_id),
            "academic_period_id": str(period_id),
        },
        files={"file": ("boletin.pdf", _fake_pdf(), "application/pdf")},
    )
    report_id = upload_response.json()["id"]

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get(f"/api/v1/reports/{report_id}/download-url")

    assert response.status_code == 404
