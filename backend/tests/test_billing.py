import secrets
from datetime import date, timedelta
from decimal import Decimal

import pytest
from httpx import AsyncClient

from tests.factories import create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")

# Vencimiento a futuro por defecto: estas pruebas verifican pagos/descuentos,
# no mora — la mora tiene su propio test con una fecha explícitamente vieja.
_FUTURE_DUE_DATE = (date.today() + timedelta(days=30)).isoformat()
_TODAY = date.today().isoformat()


async def _create_student_with_enrollment(client: AsyncClient) -> tuple[int, int]:
    student_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Iris", "last_name": "Beltrán", "birth_date": "2021-05-05", "sex": "F"},
    )
    student_id = student_response.json()["id"]

    year = 8000 + secrets.randbelow(1900)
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

    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )
    enrollment_id = enrollment_response.json()["id"]

    return student_id, enrollment_id


async def _create_concept(client: AsyncClient) -> int:
    response = await client.post(
        "/api/v1/payment-concepts",
        json={"name": f"Concepto-{secrets.token_hex(4)}", "concept_type": "MENSUALIDAD"},
    )
    return response.json()["id"]


async def _create_charge(
    client: AsyncClient,
    *,
    student_id: int,
    enrollment_id: int,
    concept_id: int,
    amount: str = "300000",
    due_date: str = _FUTURE_DUE_DATE,
    generated_at: str = _TODAY,
) -> dict:
    response = await client.post(
        "/api/v1/charges",
        json={
            "student_id": student_id,
            "enrollment_id": enrollment_id,
            "concept_id": concept_id,
            "period_label": "Marzo 2026",
            "amount": amount,
            "generated_at": generated_at,
            "due_date": due_date,
        },
    )
    return response.json()


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def test_padre_cannot_create_charge(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/charges",
        json={
            "student_id": 1,
            "enrollment_id": 1,
            "concept_id": 1,
            "period_label": "x",
            "amount": "1",
            "generated_at": "2026-01-01",
            "due_date": "2026-01-10",
        },
    )
    assert response.status_code == 403


async def test_create_charge_starts_pendiente_with_full_balance(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)

    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    assert charge["status"] == "PENDIENTE"
    assert Decimal(charge["balance"]) == Decimal("300000")
    assert Decimal(charge["paid"]) == Decimal("0")


async def test_full_payment_marks_charge_pagada(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments",
        json={"amount": "300000", "method": "TRANSFERENCIA"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PAGADA"
    assert Decimal(body["balance"]) == Decimal("0")
    assert len(body["payments"]) == 1


async def test_partial_payment_marks_charge_parcial(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments", json={"amount": "100000", "method": "EFECTIVO"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PARCIAL"
    assert Decimal(body["balance"]) == Decimal("200000")


async def test_overpayment_is_rejected(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments", json={"amount": "999999", "method": "EFECTIVO"}
    )

    assert response.status_code == 400


async def test_void_payment_restores_balance(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    pay_response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments", json={"amount": "300000", "method": "EFECTIVO"}
    )
    payment_id = pay_response.json()["payments"][0]["id"]

    void_response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments/{payment_id}/void",
        json={"reason": "Pago duplicado por error"},
    )

    assert void_response.status_code == 200
    body = void_response.json()
    assert body["status"] == "PENDIENTE"
    assert Decimal(body["balance"]) == Decimal("300000")
    assert body["payments"][0]["status"] == "ANULADO"


async def test_double_void_is_rejected(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )
    pay_response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments", json={"amount": "300000", "method": "EFECTIVO"}
    )
    payment_id = pay_response.json()["payments"][0]["id"]
    await client.post(
        f"/api/v1/charges/{charge['id']}/payments/{payment_id}/void",
        json={"reason": "primera anulación"},
    )

    second_void = await client.post(
        f"/api/v1/charges/{charge['id']}/payments/{payment_id}/void", json={"reason": "otra vez"}
    )

    assert second_void.status_code == 400


async def test_discount_reduces_balance(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/adjustments",
        json={"adjustment_type": "DESCUENTO", "amount": "50000", "reason": "Beca hermano"},
    )

    assert response.status_code == 200
    assert Decimal(response.json()["balance"]) == Decimal("250000")


async def test_adjustment_requires_exactly_one_of_amount_or_percentage(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/adjustments",
        json={
            "adjustment_type": "DESCUENTO",
            "amount": "10000",
            "percentage": "5",
            "reason": "ambos a la vez, inválido",
        },
    )

    assert response.status_code == 422


async def test_cancel_charge_sets_anulada(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/cancel",
        json={"reason": "matrícula cancelada por la familia"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ANULADA"


async def test_cannot_cancel_paid_charge(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )
    await client.post(
        f"/api/v1/charges/{charge['id']}/payments", json={"amount": "300000", "method": "EFECTIVO"}
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/cancel", json={"reason": "intento inválido"}
    )

    assert response.status_code == 400


async def test_cannot_pay_cancelled_charge(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    charge = await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )
    await client.post(
        f"/api/v1/charges/{charge['id']}/cancel", json={"reason": "matrícula cancelada"}
    )

    response = await client.post(
        f"/api/v1/charges/{charge['id']}/payments", json={"amount": "100000", "method": "EFECTIVO"}
    )

    assert response.status_code == 400


async def test_padre_sees_only_their_child_charges_in_student_statement(
    client: AsyncClient,
) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)
    await _create_charge(
        client, student_id=student_id, enrollment_id=enrollment_id, concept_id=concept_id
    )

    other_student_id, other_enrollment_id = await _create_student_with_enrollment(client)
    await _create_charge(
        client,
        student_id=other_student_id,
        enrollment_id=other_enrollment_id,
        concept_id=concept_id,
    )

    statement_response = await client.get(f"/api/v1/students/{student_id}/charges")
    assert len(statement_response.json()) == 1

    other_statement_response = await client.get(f"/api/v1/students/{other_student_id}/charges")
    assert len(other_statement_response.json()) == 1


async def test_refresh_overdue_marks_past_due_charges(client: AsyncClient) -> None:
    await _as_director(client)
    student_id, enrollment_id = await _create_student_with_enrollment(client)
    concept_id = await _create_concept(client)

    overdue_charge = await _create_charge(
        client,
        student_id=student_id,
        enrollment_id=enrollment_id,
        concept_id=concept_id,
        amount="100000",
        generated_at="2020-01-01",
        due_date="2020-01-10",
    )

    refresh_response = await client.post("/api/v1/charges/refresh-overdue")
    assert refresh_response.status_code == 200
    assert refresh_response.json()["updated"] >= 1

    charge_response = await client.get(f"/api/v1/charges/{overdue_charge['id']}")
    assert charge_response.json()["status"] == "VENCIDA"
