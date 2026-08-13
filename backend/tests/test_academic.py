import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def test_padre_cannot_create_academic_year(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/academic-years",
        json={"year": 2031, "start_date": "2031-01-15", "end_date": "2031-11-30"},
    )

    assert response.status_code == 403


async def test_create_academic_year_and_list(client: AsyncClient) -> None:
    await _as_director(client)
    year = 6000 + secrets.randbelow(2000)  # rango amplio: evita colisionar en corridas repetidas

    create_response = await client.post(
        "/api/v1/academic-years",
        json={"year": year, "start_date": f"{year}-01-15", "end_date": f"{year}-11-30"},
    )
    assert create_response.status_code == 201

    duplicate_response = await client.post(
        "/api/v1/academic-years",
        json={"year": year, "start_date": f"{year}-01-15", "end_date": f"{year}-11-30"},
    )
    assert duplicate_response.status_code == 409

    list_response = await client.get("/api/v1/academic-years")
    assert any(y["year"] == year for y in list_response.json())


async def test_invalid_date_range_is_rejected(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.post(
        "/api/v1/academic-years",
        json={"year": 2077, "start_date": "2077-11-30", "end_date": "2077-01-15"},
    )

    assert response.status_code == 422


async def test_set_current_academic_year_unsets_others(client: AsyncClient) -> None:
    await _as_director(client)
    year_a = 2000 + secrets.randbelow(1000) + 2200
    year_b = year_a + 1

    resp_a = await client.post(
        "/api/v1/academic-years",
        json={
            "year": year_a,
            "start_date": f"{year_a}-01-15",
            "end_date": f"{year_a}-11-30",
            "is_current": True,
        },
    )
    resp_b = await client.post(
        "/api/v1/academic-years",
        json={"year": year_b, "start_date": f"{year_b}-01-15", "end_date": f"{year_b}-11-30"},
    )
    year_b_id = resp_b.json()["id"]

    set_current_response = await client.post(f"/api/v1/academic-years/{year_b_id}/set-current")
    assert set_current_response.status_code == 200

    years_by_id = {y["id"]: y for y in (await client.get("/api/v1/academic-years")).json()}
    assert years_by_id[year_b_id]["is_current"] is True
    assert years_by_id[resp_a.json()["id"]]["is_current"] is False


async def test_create_period_under_year(client: AsyncClient) -> None:
    await _as_director(client)
    year = 3000 + secrets.randbelow(500)
    year_response = await client.post(
        "/api/v1/academic-years",
        json={"year": year, "start_date": f"{year}-01-15", "end_date": f"{year}-11-30"},
    )
    year_id = year_response.json()["id"]

    period_response = await client.post(
        f"/api/v1/academic-years/{year_id}/periods",
        json={
            "name": "Periodo 1",
            "order": 1,
            "start_date": f"{year}-01-15",
            "end_date": f"{year}-03-30",
        },
    )
    assert period_response.status_code == 201

    list_response = await client.get(f"/api/v1/academic-years/{year_id}/periods")
    assert len(list_response.json()) == 1


async def test_duplicate_grade_name_returns_409(client: AsyncClient) -> None:
    await _as_director(client)
    name = f"Grado-{secrets.token_hex(4)}"

    first = await client.post("/api/v1/grades", json={"name": name, "order": 1})
    assert first.status_code == 201

    second = await client.post("/api/v1/grades", json={"name": name, "order": 2})
    assert second.status_code == 409


async def test_deactivate_grade(client: AsyncClient) -> None:
    await _as_director(client)
    name = f"Grado-{secrets.token_hex(4)}"
    create_response = await client.post("/api/v1/grades", json={"name": name, "order": 1})
    grade_id = create_response.json()["id"]

    update_response = await client.patch(f"/api/v1/grades/{grade_id}", json={"active": False})
    assert update_response.status_code == 200
    assert update_response.json()["active"] is False


async def test_create_course_under_grade_and_year(client: AsyncClient) -> None:
    await _as_director(client)
    year = 4000 + secrets.randbelow(500)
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
        json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 15},
    )
    assert course_response.status_code == 201

    duplicate_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
    )
    assert duplicate_response.status_code == 409

    list_response = await client.get(
        "/api/v1/courses", params={"academic_year_id": year_id, "grade_id": grade_id}
    )
    assert len(list_response.json()) == 1


async def test_create_and_update_document_type(client: AsyncClient) -> None:
    await _as_director(client)

    create_response = await client.post(
        "/api/v1/document-types",
        json={"name": f"Doc-{secrets.token_hex(4)}", "requirement": "OPCIONAL"},
    )
    assert create_response.status_code == 201
    doc_type_id = create_response.json()["id"]

    update_response = await client.patch(
        f"/api/v1/document-types/{doc_type_id}", json={"requirement": "OBLIGATORIO"}
    )
    assert update_response.status_code == 200
    assert update_response.json()["requirement"] == "OBLIGATORIO"
