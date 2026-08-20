import secrets
from datetime import UTC, datetime

import pytest
from httpx import AsyncClient

from app.db import session as db_session
from app.db.models import Guardian, MessageRead, Student, User
from app.repositories import messaging as messaging_repo
from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_padre(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def test_director_cannot_start_conversation(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.post("/api/v1/conversations")

    assert response.status_code == 400


async def test_padre_starts_conversation_and_sends_message(client: AsyncClient) -> None:
    await _as_padre(client)

    create_response = await client.post("/api/v1/conversations")
    assert create_response.status_code == 201
    conversation_id = create_response.json()["id"]

    message_response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Hola, tengo una duda."}
    )
    assert message_response.status_code == 201
    assert message_response.json()["body"] == "Hola, tengo una duda."


async def test_starting_conversation_twice_is_idempotent(client: AsyncClient) -> None:
    await _as_padre(client)

    first = await client.post("/api/v1/conversations")
    second = await client.post("/api/v1/conversations")

    assert first.json()["id"] == second.json()["id"]


async def test_conversations_pagination_orders_by_created_desc_and_reports_total(
    client: AsyncClient,
) -> None:
    """Fase 36: `/conversations` pasa de traer todo a paginar de verdad —

    mismo patrón que `test_events`/`test_gallery`. Dos PADRES distintos
    porque un mismo PADRE tiene como máximo una conversación (mensajería
    "básica", ver `messaging_repo.get_conversation_for_padre`).
    """
    padre_a = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre_a, "Pass1234!")
    older_id = (await client.post("/api/v1/conversations")).json()["id"]

    padre_b = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre_b, "Pass1234!")
    newer_id = (await client.post("/api/v1/conversations")).json()["id"]

    await _as_director(client)
    page1 = (await client.get("/api/v1/conversations", params={"page": 1, "page_size": 1})).json()
    assert len(page1["items"]) == 1
    assert page1["items"][0]["id"] == newer_id
    assert page1["meta"]["page"] == 1
    assert page1["meta"]["page_size"] == 1
    assert page1["meta"]["total"] >= 2
    assert page1["meta"]["pages"] >= 2

    page2 = (await client.get("/api/v1/conversations", params={"page": 2, "page_size": 1})).json()
    assert page2["items"][0]["id"] == older_id


async def test_padre_conversation_list_is_paginated_and_scoped_to_own(
    client: AsyncClient,
) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]

    body = (await client.get("/api/v1/conversations", params={"page_size": 1})).json()

    assert body["meta"]["total"] == 1
    assert body["items"][0]["id"] == conversation_id


async def test_new_director_sees_conversation_created_before_they_existed(
    client: AsyncClient,
) -> None:
    """Un director que se crea DESPUÉS de que la conversación ya existía

    debe poder verla igual — un padre no debería quedar "atrapado" hablando
    solo con los directores que existían en el momento en que escribió por
    primera vez.
    """
    await _as_padre(client)
    create_response = await client.post("/api/v1/conversations")
    conversation_id = create_response.json()["id"]
    await client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        data={"body": "¿Hay reunión el viernes?"},
    )

    new_director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, new_director, "Pass1234!")

    detail_response = await client.get(f"/api/v1/conversations/{conversation_id}")
    assert detail_response.status_code == 200

    list_response = await client.get("/api/v1/conversations")
    ids = {c["id"] for c in list_response.json()["items"]}
    assert conversation_id in ids

    reply_response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Sí, a las 4pm."}
    )
    assert reply_response.status_code == 201


async def test_unrelated_padre_cannot_view_other_conversation(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]

    await _as_padre(client)
    response = await client.get(f"/api/v1/conversations/{conversation_id}")

    assert response.status_code == 404


async def test_mark_conversation_read_clears_unread_count(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    await client.post(
        f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Mensaje 1"}
    )

    await _as_director(client)
    unread_before = (await client.get(f"/api/v1/conversations/{conversation_id}")).json()[
        "unread_count"
    ]
    assert unread_before >= 1

    read_response = await client.post(f"/api/v1/conversations/{conversation_id}/read")
    assert read_response.status_code == 204

    unread_after = (await client.get(f"/api/v1/conversations/{conversation_id}")).json()[
        "unread_count"
    ]
    assert unread_after == 0


async def test_mark_conversation_read_recovers_from_concurrent_duplicate(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regresión de un hallazgo de la Fase 30, misma familia que el bug de

    mensajería de la Fase 28: dos requests casi simultáneos a "marcar como
    leído" (el doble-montaje de efectos de React StrictMode en dev al
    montar `/portal/mensajes`, o dos pestañas en producción) pueden
    calcular el mismo conjunto de "no leídos" antes de que ninguno
    confirme su `INSERT` — el segundo choca contra la primary key
    compuesta de `MessageRead` (`message_id`, `user_id`).

    Se fuerza el conflicto deterministamente en vez de depender de timing
    real (mismo motivo que la Fase 28): se inserta directamente la fila
    "ganadora" como si otro request ya la hubiera confirmado, y se
    parchea `list_unread_message_ids` para que este request igual la vea
    como "no leída" — exactamente el efecto observable de la carrera real,
    sin pelear con el pool de conexiones async de SQLAlchemy.
    """
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    message_id = (
        await client.post(
            f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Hola"}
        )
    ).json()["id"]

    async with db_session.AsyncSessionLocal() as session:
        session.add(MessageRead(message_id=message_id, user_id=padre.id, read_at=datetime.now(UTC)))
        await session.commit()

    async def stale_unread_message_ids(db, conversation_id, user_id):
        return [message_id]

    monkeypatch.setattr(messaging_repo, "list_unread_message_ids", stale_unread_message_ids)

    response = await client.post(f"/api/v1/conversations/{conversation_id}/read")

    assert response.status_code == 204


async def test_list_messages_paginated(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    for i in range(3):
        await client.post(
            f"/api/v1/conversations/{conversation_id}/messages", data={"body": f"Mensaje {i}"}
        )

    response = await client.get(f"/api/v1/conversations/{conversation_id}/messages")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3
    # Fase 36: `pages` faltaba en esta respuesta desde siempre, a
    # diferencia de todos los demás listados paginados del sistema.
    assert body["pages"] == 1


# --- Fase 42: archivos adjuntos ------------------------------------------


def _fake_pdf(marker: bytes = b"contenido") -> bytes:
    return b"%PDF-1.4\n" + marker


async def test_send_message_with_attachment_and_no_body(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]

    response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        files={"file": ("comprobante.pdf", _fake_pdf(), "application/pdf")},
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["body"] is None
    assert body["attachment_filename"] == "comprobante.pdf"


async def test_send_message_rejects_empty_body_and_no_attachment(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]

    response = await client.post(f"/api/v1/conversations/{conversation_id}/messages", data={})

    assert response.status_code == 400


async def test_send_message_rejects_invalid_attachment_type(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]

    response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        data={"body": "Adjunto un archivo raro"},
        files={"file": ("virus.exe", b"MZ\x90\x00binario", "application/octet-stream")},
    )

    assert response.status_code == 400


async def test_only_conversation_participants_can_download_attachment(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    message_id = (
        await client.post(
            f"/api/v1/conversations/{conversation_id}/messages",
            files={"file": ("foto.png", b"\x89PNG\r\n\x1a\n" + b"contenido", "image/png")},
        )
    ).json()["id"]

    download_url_response = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages/{message_id}/attachment/download-url"
    )
    assert download_url_response.status_code == 200
    download_path = download_url_response.json()["url"]

    download_response = await client.get(download_path)
    assert download_response.status_code == 200
    assert download_response.headers["content-type"] == "image/png"
    assert download_response.content == b"\x89PNG\r\n\x1a\n" + b"contenido"

    await _as_padre(client)
    forbidden_response = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages/{message_id}/attachment/download-url"
    )
    assert forbidden_response.status_code == 404


async def test_message_without_attachment_has_no_download_url(client: AsyncClient) -> None:
    await _as_padre(client)
    conversation_id = (await client.post("/api/v1/conversations")).json()["id"]
    message_id = (
        await client.post(
            f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Solo texto"}
        )
    ).json()["id"]

    response = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages/{message_id}/attachment/download-url"
    )

    assert response.status_code == 404


# --- Fase 41: Docente↔Padre, Director↔Docente, Docente↔Estudiante --------


async def _setup_course_with_teacher_and_student(
    client: AsyncClient, *, teacher_user_id: int
) -> tuple[int, int]:
    """Como Director: crea año/grado/curso/materia, asigna `teacher_user_id`

    a esa materia+curso, matricula un estudiante nuevo — devuelve
    `(student_id, subject_id)`. El caller decide qué hacer con el
    estudiante (vincular acudiente, darle cuenta propia, etc.).
    """
    year = await create_academic_year(client)
    grade_id = (
        await client.post(
            "/api/v1/grades", json={"name": f"Grado-msg-{secrets.token_hex(4)}", "order": 1}
        )
    ).json()["id"]
    course_id = (
        await client.post(
            "/api/v1/courses",
            json={
                "grade_id": grade_id,
                "academic_year_id": year["id"],
                "name": "A",
                "capacity": 10,
            },
        )
    ).json()["id"]
    subject_id = (
        await client.post("/api/v1/subjects", json={"name": f"Materia-msg-{secrets.token_hex(4)}"})
    ).json()["id"]
    assignment_response = await client.post(
        "/api/v1/teacher-assignments",
        json={"course_id": course_id, "subject_id": subject_id, "teacher_user_id": teacher_user_id},
    )
    assert assignment_response.status_code == 201, assignment_response.text

    student_id = (
        await client.post(
            "/api/v1/students",
            json={
                "first_name": "Nico",
                "last_name": "Ríos",
                "birth_date": "2019-03-10",
                "sex": "M",
            },
        )
    ).json()["id"]
    enrollment_response = await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year["id"], "course_id": course_id},
    )
    assert enrollment_response.status_code == 201, enrollment_response.text

    return student_id, subject_id


async def _link_activated_guardian(client: AsyncClient, *, student_id: int) -> int:
    """Como Director: crea un acudiente, lo vincula, y le da cuenta activa

    directamente por base de datos (evita el viaje de correo/token — estos
    tests no necesitan probar ESE flujo, ya cubierto en test_guardians.py).
    Devuelve el `user_id` de la cuenta del acudiente.
    """
    guardian_response = await client.post(
        "/api/v1/guardians",
        json={
            "first_name": "Lucía",
            "last_name": "Ríos",
            "doc_type": "CC",
            "doc_number": f"MSG{secrets.token_hex(5)}",
        },
    )
    guardian_id = guardian_response.json()["id"]
    await client.post(
        f"/api/v1/students/{student_id}/guardians",
        json={"guardian_id": guardian_id, "relationship_type": "PADRE"},
    )
    guardian_user = await create_user(password="Pass1234!", role_name="PADRE")
    async with db_session.AsyncSessionLocal() as session:
        record = await session.get(Guardian, guardian_id)
        assert record is not None
        record.user_id = guardian_user.id
        await session.commit()
    return guardian_user.id


async def _give_student_account(client: AsyncClient, *, student_id: int) -> int:
    """Como Director: le da cuenta propia al estudiante — mismo atajo por

    base de datos que `_link_activated_guardian`.
    """
    email = f"estudiante-msg-{secrets.token_hex(5)}@example.internal"
    await client.patch(f"/api/v1/students/{student_id}", json={"email": email})
    student_user = await create_user(password="Pass1234!", role_name="ESTUDIANTE")
    async with db_session.AsyncSessionLocal() as session:
        record = await session.get(Student, student_id)
        assert record is not None
        record.user_id = student_user.id
        await session.commit()
    return student_user.id


async def test_docente_starts_conversation_with_direction(client: AsyncClient) -> None:
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await login(client, docente, "Pass1234!")

    create_response = await client.post("/api/v1/conversations")
    assert create_response.status_code == 201
    assert create_response.json()["kind"] == "DIRECTOR_DOCENTE"
    assert create_response.json()["counterpart_label"] == "Dirección"

    message_response = await client.post(
        f"/api/v1/conversations/{create_response.json()['id']}/messages",
        data={"body": "¿Cuándo es la reunión de profesores?"},
    )
    assert message_response.status_code == 201


async def test_director_sees_docente_conversation_but_padre_conversation_is_separate(
    client: AsyncClient,
) -> None:
    docente = await create_user(password="Pass1234!", role_name="DOCENTE")
    await login(client, docente, "Pass1234!")
    docente_conv_id = (await client.post("/api/v1/conversations")).json()["id"]

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")
    padre_conv_id = (await client.post("/api/v1/conversations")).json()["id"]

    await _as_director(client)
    ids = {c["id"] for c in (await client.get("/api/v1/conversations")).json()["items"]}
    assert docente_conv_id in ids
    assert padre_conv_id in ids

    docente_detail = (await client.get(f"/api/v1/conversations/{docente_conv_id}")).json()
    assert docente_detail["kind"] == "DIRECTOR_DOCENTE"
    padre_detail = (await client.get(f"/api/v1/conversations/{padre_conv_id}")).json()
    assert padre_detail["kind"] == "DIRECTOR_PADRE"


async def test_padre_messages_teacher_of_their_child(client: AsyncClient) -> None:
    teacher = await create_user(password="Pass1234!", role_name="DOCENTE")

    await _as_director(client)
    student_id, _ = await _setup_course_with_teacher_and_student(client, teacher_user_id=teacher.id)
    guardian_user_id = await _link_activated_guardian(client, student_id=student_id)

    async with db_session.AsyncSessionLocal() as session:
        guardian_user = await session.get(User, guardian_user_id)
        assert guardian_user is not None
        guardian_email = guardian_user.email

    await client.post("/api/v1/auth/login", json={"email": guardian_email, "password": "Pass1234!"})
    contacts = (await client.get("/api/v1/conversations/contacts")).json()
    assert any(t["user_id"] == teacher.id for t in contacts["teachers"])

    start_response = await client.post(
        "/api/v1/conversations/with-teacher", json={"teacher_user_id": teacher.id}
    )
    assert start_response.status_code == 201, start_response.text
    assert start_response.json()["kind"] == "DOCENTE_PADRE"
    conversation_id = start_response.json()["id"]

    message_response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        data={"body": "¿Cómo va mi hijo en la materia?"},
    )
    assert message_response.status_code == 201

    # Idempotente: pedirlo de nuevo devuelve la misma conversación.
    again = await client.post(
        "/api/v1/conversations/with-teacher", json={"teacher_user_id": teacher.id}
    )
    assert again.json()["id"] == conversation_id

    await login(client, teacher, "Pass1234!")
    teacher_ids = {c["id"] for c in (await client.get("/api/v1/conversations")).json()["items"]}
    assert conversation_id in teacher_ids
    reply_response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages", data={"body": "Va muy bien."}
    )
    assert reply_response.status_code == 201


async def test_padre_cannot_message_unrelated_teacher(client: AsyncClient) -> None:
    unrelated_teacher = await create_user(password="Pass1234!", role_name="DOCENTE")
    await _as_padre(client)

    response = await client.post(
        "/api/v1/conversations/with-teacher", json={"teacher_user_id": unrelated_teacher.id}
    )

    assert response.status_code == 403


async def test_teacher_messages_guardian_and_student_of_their_course(client: AsyncClient) -> None:
    teacher = await create_user(password="Pass1234!", role_name="DOCENTE")

    await _as_director(client)
    student_id, _ = await _setup_course_with_teacher_and_student(client, teacher_user_id=teacher.id)
    guardian_user_id = await _link_activated_guardian(client, student_id=student_id)
    student_user_id = await _give_student_account(client, student_id=student_id)

    await login(client, teacher, "Pass1234!")
    contacts = (await client.get("/api/v1/conversations/contacts")).json()
    assert any(g["user_id"] == guardian_user_id for g in contacts["guardians"])
    assert any(s["user_id"] == student_user_id for s in contacts["students"])

    guardian_conv = await client.post(
        "/api/v1/conversations/with-guardian", json={"guardian_user_id": guardian_user_id}
    )
    assert guardian_conv.status_code == 201
    assert guardian_conv.json()["kind"] == "DOCENTE_PADRE"

    student_conv = await client.post(
        "/api/v1/conversations/with-student", json={"student_user_id": student_user_id}
    )
    assert student_conv.status_code == 201
    assert student_conv.json()["kind"] == "DOCENTE_ESTUDIANTE"

    my_conversations = {
        c["id"] for c in (await client.get("/api/v1/conversations")).json()["items"]
    }
    assert guardian_conv.json()["id"] in my_conversations
    assert student_conv.json()["id"] in my_conversations


async def test_teacher_cannot_message_guardian_of_unrelated_student(client: AsyncClient) -> None:
    teacher = await create_user(password="Pass1234!", role_name="DOCENTE")

    await _as_director(client)
    other_teacher = await create_user(password="Pass1234!", role_name="DOCENTE")
    student_id, _ = await _setup_course_with_teacher_and_student(
        client, teacher_user_id=other_teacher.id
    )
    guardian_user_id = await _link_activated_guardian(client, student_id=student_id)

    await login(client, teacher, "Pass1234!")
    response = await client.post(
        "/api/v1/conversations/with-guardian", json={"guardian_user_id": guardian_user_id}
    )

    assert response.status_code == 403


async def test_director_cannot_view_docente_padre_conversation(client: AsyncClient) -> None:
    teacher = await create_user(password="Pass1234!", role_name="DOCENTE")

    await _as_director(client)
    student_id, _ = await _setup_course_with_teacher_and_student(client, teacher_user_id=teacher.id)
    guardian_user_id = await _link_activated_guardian(client, student_id=student_id)

    await login(client, teacher, "Pass1234!")
    conversation_id = (
        await client.post(
            "/api/v1/conversations/with-guardian", json={"guardian_user_id": guardian_user_id}
        )
    ).json()["id"]

    await _as_director(client)
    response = await client.get(f"/api/v1/conversations/{conversation_id}")

    assert response.status_code == 404


async def test_student_messages_own_teacher(client: AsyncClient) -> None:
    teacher = await create_user(password="Pass1234!", role_name="DOCENTE")

    await _as_director(client)
    student_id, _ = await _setup_course_with_teacher_and_student(client, teacher_user_id=teacher.id)
    student_user_id = await _give_student_account(client, student_id=student_id)

    async with db_session.AsyncSessionLocal() as session:
        student_user = await session.get(User, student_user_id)
        assert student_user is not None
        student_email = student_user.email

    await client.post("/api/v1/auth/login", json={"email": student_email, "password": "Pass1234!"})
    contacts = (await client.get("/api/v1/conversations/contacts")).json()
    assert any(t["user_id"] == teacher.id for t in contacts["teachers"])

    start_response = await client.post(
        "/api/v1/conversations/with-teacher", json={"teacher_user_id": teacher.id}
    )
    assert start_response.status_code == 201
    assert start_response.json()["kind"] == "DOCENTE_ESTUDIANTE"

    listing = (await client.get("/api/v1/conversations")).json()["items"]
    assert all(c["kind"] == "DOCENTE_ESTUDIANTE" for c in listing)
