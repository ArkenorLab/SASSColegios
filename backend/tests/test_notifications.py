import logging
import secrets
from datetime import date, timedelta

import pytest
from httpx import AsyncClient

from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")

_TODAY = date.today().isoformat()
_FUTURE_DUE_DATE = (date.today() + timedelta(days=30)).isoformat()


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


def _fake_pdf(marker: bytes = b"contenido") -> bytes:
    return b"%PDF-1.4\n" + marker


async def _create_student(client: AsyncClient, **overrides: object) -> int:
    payload = {"first_name": "Nico", "last_name": "Ríos", "birth_date": "2021-01-01", "sex": "M"}
    payload.update(overrides)
    response = await client.post("/api/v1/students", json=payload)
    return response.json()["id"]


async def _create_and_activate_guardian(
    client: AsyncClient, caplog: pytest.LogCaptureFixture, *, student_id: int
) -> str:
    """Mismo patrón que `test_events.py::_create_and_activate_guardian`:

    crea un acudiente, lo vincula al estudiante y activa su cuenta con el
    token real del correo de desarrollo. Devuelve el email ya activado
    (contraseña fija "ClavePadre123!").
    """
    guardian_email = f"padre-notif-{secrets.token_hex(5)}@example.internal"
    guardian_response = await client.post(
        "/api/v1/guardians",
        json={
            "first_name": "Lucía",
            "last_name": "Ríos",
            "doc_type": "CC",
            "doc_number": f"N{secrets.token_hex(5)}",
            "email": guardian_email,
        },
    )
    guardian_id = guardian_response.json()["id"]
    await client.post(
        f"/api/v1/students/{student_id}/guardians",
        json={"guardian_id": guardian_id, "relationship_type": "PADRE"},
    )
    await client.post(f"/api/v1/guardians/{guardian_id}/create-account")

    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-account", json={"token": token, "password": "ClavePadre123!"}
    )
    return guardian_email


async def test_unauthenticated_request_returns_401(client: AsyncClient) -> None:
    response = await client.get("/api/v1/notifications")

    assert response.status_code == 401


async def test_sending_a_message_notifies_the_other_side(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    # El director tiene que existir ANTES de que el padre escriba: el
    # reparto de notificaciones consulta "todos los DIRECTOR de la
    # institución" en el momento del mensaje, nunca retroactivamente.
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    await client.post(f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Hola"})

    await login(client, director, "Pass1234!")

    unread = await client.get("/api/v1/notifications/unread-count")
    assert unread.json()["unread"] >= 1

    notifications = (await client.get("/api/v1/notifications")).json()["items"]
    assert any(n["type"] == "NUEVO_MENSAJE" for n in notifications)


async def test_mark_notification_read_and_read_all(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    await client.post(f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Hola"})

    await login(client, director, "Pass1234!")
    notifications_page = (await client.get("/api/v1/notifications")).json()
    first_notification = next(
        n for n in notifications_page["items"] if n["type"] == "NUEVO_MENSAJE"
    )

    read_response = await client.post(f"/api/v1/notifications/{first_notification['id']}/read")
    assert read_response.status_code == 200
    assert read_response.json()["read_at"] is not None

    only_unread = (await client.get("/api/v1/notifications", params={"unread_only": True})).json()
    assert all(n["id"] != first_notification["id"] for n in only_unread["items"])

    read_all_response = await client.post("/api/v1/notifications/read-all")
    assert read_all_response.status_code == 204
    assert (await client.get("/api/v1/notifications/unread-count")).json()["unread"] == 0


async def test_cannot_mark_someone_elses_notification_as_read(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    await client.post(f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Hola"})

    await login(client, director, "Pass1234!")
    notifications = (await client.get("/api/v1/notifications")).json()["items"]
    notification_id = next(n for n in notifications if n["type"] == "NUEVO_MENSAJE")["id"]

    other_padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, other_padre, "Pass1234!")

    response = await client.post(f"/api/v1/notifications/{notification_id}/read")

    assert response.status_code == 404


async def test_mensualidad_generada_notifies_guardian(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await _as_director(client)
    student_id = await _create_student(client)
    guardian_email = await _create_and_activate_guardian(client, caplog, student_id=student_id)

    await login(client, await create_user(password="Pass1234!", role_name="DIRECTOR"), "Pass1234!")
    year_id = (await create_academic_year(client))["id"]
    grade_id = (
        await client.post(
            "/api/v1/grades", json={"name": f"Grado-{secrets.token_hex(4)}", "order": 1}
        )
    ).json()["id"]
    course_id = (
        await client.post(
            "/api/v1/courses",
            json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
        )
    ).json()["id"]
    enrollment_id = (
        await client.post(
            "/api/v1/enrollments",
            json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
        )
    ).json()["id"]
    concept_id = (
        await client.post(
            "/api/v1/payment-concepts",
            json={"name": f"Concepto-{secrets.token_hex(4)}", "concept_type": "MENSUALIDAD"},
        )
    ).json()["id"]

    charge_response = await client.post(
        "/api/v1/charges",
        json={
            "student_id": student_id,
            "enrollment_id": enrollment_id,
            "concept_id": concept_id,
            "period_label": "Marzo 2026",
            "amount": "300000",
            "generated_at": _TODAY,
            "due_date": _FUTURE_DUE_DATE,
        },
    )
    assert charge_response.status_code == 201

    await client.post(
        "/api/v1/auth/login", json={"email": guardian_email, "password": "ClavePadre123!"}
    )
    notifications = (await client.get("/api/v1/notifications")).json()["items"]
    assert any(n["type"] == "MENSUALIDAD_GENERADA" for n in notifications)


async def test_mensualidad_vencida_notifies_guardian_on_refresh(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await _as_director(client)
    student_id = await _create_student(client)
    guardian_email = await _create_and_activate_guardian(client, caplog, student_id=student_id)

    await login(client, await create_user(password="Pass1234!", role_name="DIRECTOR"), "Pass1234!")
    year_id = (await create_academic_year(client))["id"]
    grade_id = (
        await client.post(
            "/api/v1/grades", json={"name": f"Grado-{secrets.token_hex(4)}", "order": 1}
        )
    ).json()["id"]
    course_id = (
        await client.post(
            "/api/v1/courses",
            json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
        )
    ).json()["id"]
    enrollment_id = (
        await client.post(
            "/api/v1/enrollments",
            json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
        )
    ).json()["id"]
    concept_id = (
        await client.post(
            "/api/v1/payment-concepts",
            json={"name": f"Concepto-{secrets.token_hex(4)}", "concept_type": "MENSUALIDAD"},
        )
    ).json()["id"]
    await client.post(
        "/api/v1/charges",
        json={
            "student_id": student_id,
            "enrollment_id": enrollment_id,
            "concept_id": concept_id,
            "period_label": "Enero 2020",
            "amount": "100000",
            "generated_at": "2020-01-01",
            "due_date": "2020-01-10",
        },
    )

    refresh_response = await client.post("/api/v1/charges/refresh-overdue")
    assert refresh_response.status_code == 200

    await client.post(
        "/api/v1/auth/login", json={"email": guardian_email, "password": "ClavePadre123!"}
    )
    notifications = (await client.get("/api/v1/notifications")).json()["items"]
    assert any(n["type"] == "MENSUALIDAD_VENCIDA" for n in notifications)


async def test_nuevo_boletin_notifies_guardian(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await _as_director(client)
    student_id = await _create_student(client)
    guardian_email = await _create_and_activate_guardian(client, caplog, student_id=student_id)

    await login(client, await create_user(password="Pass1234!", role_name="DIRECTOR"), "Pass1234!")
    year = await create_academic_year(client)
    period_id = (
        await client.post(
            f"/api/v1/academic-years/{year['id']}/periods",
            json={
                "name": "Periodo 1",
                "order": 1,
                "start_date": year["start_date"],
                "end_date": year["end_date"],
            },
        )
    ).json()["id"]

    upload_response = await client.post(
        "/api/v1/reports",
        data={
            "student_id": str(student_id),
            "academic_year_id": str(year["id"]),
            "academic_period_id": str(period_id),
        },
        files={"file": ("boletin.pdf", _fake_pdf(), "application/pdf")},
    )
    assert upload_response.status_code == 201

    await client.post(
        "/api/v1/auth/login", json={"email": guardian_email, "password": "ClavePadre123!"}
    )
    notifications = (await client.get("/api/v1/notifications")).json()["items"]
    assert any(n["type"] == "NUEVO_BOLETIN" for n in notifications)


async def test_nuevo_evento_solo_padres_notifies_guardian_but_not_estudiante(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """`SOLO_PADRES` nunca es visible para ESTUDIANTE (Fase 38) — el reparto

    de notificaciones de eventos (Fase 39) respeta la misma regla que ya
    aplica `_estudiante_visibility_filter` para listar eventos.
    """
    caplog.set_level(logging.INFO)
    await _as_director(client)
    student_id = await _create_student(client)
    guardian_email = await _create_and_activate_guardian(client, caplog, student_id=student_id)

    await login(client, await create_user(password="Pass1234!", role_name="DIRECTOR"), "Pass1234!")
    estudiante_email = f"estudiante-notif-{secrets.token_hex(5)}@example.internal"
    await client.patch(f"/api/v1/students/{student_id}", json={"email": estudiante_email})
    await client.post(f"/api/v1/students/{student_id}/create-account")
    token_line = next(
        line
        for line in caplog.text.splitlines()
        if "[DEV EMAIL]" in line and estudiante_email in line
    )
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-student-account",
        json={"token": token, "password": "ClaveEstudiante123!"},
    )

    await login(client, await create_user(password="Pass1234!", role_name="DIRECTOR"), "Pass1234!")
    event_response = await client.post(
        "/api/v1/events",
        json={
            "title": "Reunión de padres",
            "event_date": (date.today() + timedelta(days=5)).isoformat(),
            "visibility": "SOLO_PADRES",
        },
    )
    assert event_response.status_code == 201

    await client.post(
        "/api/v1/auth/login", json={"email": guardian_email, "password": "ClavePadre123!"}
    )
    padre_notifications = (await client.get("/api/v1/notifications")).json()["items"]
    assert any(n["type"] == "NUEVO_EVENTO" for n in padre_notifications)

    await client.post(
        "/api/v1/auth/login",
        json={"email": estudiante_email, "password": "ClaveEstudiante123!"},
    )
    estudiante_notifications = (await client.get("/api/v1/notifications")).json()["items"]
    assert all(n["type"] != "NUEVO_EVENTO" for n in estudiante_notifications)
