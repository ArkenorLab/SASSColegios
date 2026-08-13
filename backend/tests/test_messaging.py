import pytest
from httpx import AsyncClient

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
    ids = {c["id"] for c in list_response.json()}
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
