import secrets
from decimal import Decimal

import pytest
from httpx import AsyncClient

from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _get_summary(client: AsyncClient) -> dict:
    response = await client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200, response.text
    return response.json()


async def _create_student_with_enrollment(client: AsyncClient) -> tuple[int, int]:
    student_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Dana", "last_name": "Ríos", "birth_date": "2021-03-03", "sex": "F"},
    )
    student_id = student_response.json()["id"]

    year_id = (await create_academic_year(client))["id"]
    grade_response = await client.post(
        "/api/v1/grades", json={"name": f"Grado-dash-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]
    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
    )
    course_id = course_response.json()["id"]

    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    enrollment_id = enrollment_response.json()["id"]

    return student_id, enrollment_id


async def test_padre_cannot_view_dashboard_summary(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.get("/api/v1/dashboard/summary")

    assert response.status_code == 403


async def test_dashboard_summary_shape(client: AsyncClient) -> None:
    await _as_director(client)

    summary = await _get_summary(client)

    assert "academic_year" in summary
    assert isinstance(summary["students_by_status"], dict)
    assert isinstance(summary["total_active_students"], int)
    assert isinstance(summary["enrollments_by_status"], dict)
    cartera = summary["cartera"]
    assert {"total_balance", "total_overdue", "overdue_count", "open_charges_count"} <= set(cartera)
    payments = summary["payments_this_month"]
    assert {"total", "count"} <= set(payments)


async def test_new_charge_increases_cartera_balance(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_response = await client.post(
        "/api/v1/payment-concepts", json={"name": "Concepto-dash", "concept_type": "MENSUALIDAD"}
    )
    concept_id = concept_response.json()["id"]

    before = await _get_summary(client)

    await client.post(
        "/api/v1/charges",
        json={
            "student_id": student_id,
            "enrollment_id": enrollment_id,
            "concept_id": concept_id,
            "period_label": "Dashboard test",
            "amount": "150000",
            "generated_at": "2026-01-01",
            "due_date": "2026-12-31",
        },
    )

    after = await _get_summary(client)

    balance_delta = Decimal(after["cartera"]["total_balance"]) - Decimal(
        before["cartera"]["total_balance"]
    )
    assert balance_delta == Decimal("150000")
    assert after["cartera"]["open_charges_count"] == before["cartera"]["open_charges_count"] + 1


async def test_full_payment_increases_payments_this_month(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_response = await client.post(
        "/api/v1/payment-concepts", json={"name": "Concepto-dash-2", "concept_type": "MENSUALIDAD"}
    )
    concept_id = concept_response.json()["id"]
    charge_response = await client.post(
        "/api/v1/charges",
        json={
            "student_id": student_id,
            "enrollment_id": enrollment_id,
            "concept_id": concept_id,
            "period_label": "Dashboard pago",
            "amount": "80000",
            "generated_at": "2026-01-01",
            "due_date": "2026-12-31",
        },
    )
    charge_id = charge_response.json()["id"]

    before = await _get_summary(client)

    await client.post(
        f"/api/v1/charges/{charge_id}/payments", json={"amount": "80000", "method": "EFECTIVO"}
    )

    after = await _get_summary(client)

    total_delta = Decimal(after["payments_this_month"]["total"]) - Decimal(
        before["payments_this_month"]["total"]
    )
    assert total_delta == Decimal("80000")
    assert after["payments_this_month"]["count"] == before["payments_this_month"]["count"] + 1


async def test_confirming_enrollment_increases_active_students(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)

    before = await _get_summary(client)

    await client.post(f"/api/v1/enrollments/{enrollment_id}/status", json={"status": "MATRICULADO"})

    after = await _get_summary(client)

    assert after["total_active_students"] == before["total_active_students"] + 1
