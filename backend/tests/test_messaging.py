from datetime import UTC, datetime

import pytest
from httpx import AsyncClient

from app.db import session as db_session
from app.db.models import MessageRead
from app.repositories import messaging as messaging_repo
from tests.factories import create_user, login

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
        f"/api/v1/conversations/{conversation_id}/messages", json={"body": "Hola, tengo una duda."}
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
        json={"body": "¿Hay reunión el viernes?"},
    )

    new_director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, new_director, "Pass1234!")

    detail_response = await client.get(f"/api/v1/conversations/{conversation_id}")
    assert detail_response.status_code == 200

    list_response = await client.get("/api/v1/conversations")
    ids = {c["id"] for c in list_response.json()["items"]}
    assert conversation_id in ids

    reply_response = await client.post(
        f"/api/v1/conversations/{conversation_id}/messages", json={"body": "Sí, a las 4pm."}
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
        f"/api/v1/conversations/{conversation_id}/messages", json={"body": "Mensaje 1"}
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
            f"/api/v1/conversations/{conversation_id}/messages", json={"body": "Hola"}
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
            f"/api/v1/conversations/{conversation_id}/messages", json={"body": f"Mensaje {i}"}
        )

    response = await client.get(f"/api/v1/conversations/{conversation_id}/messages")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3
    # Fase 36: `pages` faltaba en esta respuesta desde siempre, a
    # diferencia de todos los demás listados paginados del sistema.
    assert body["pages"] == 1
