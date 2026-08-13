import secrets

import pytest
from httpx import AsyncClient

from tests.factories import create_academic_year, create_user, login

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _as_director(client: AsyncClient) -> None:
    director = await create_user(password="Pass1234!", role_name="DIRECTOR")
    await login(client, director, "Pass1234!")


async def _setup_year_and_course(client: AsyncClient) -> int:
    year_id = (await create_academic_year(client))["id"]
    grade_response = await client.post(
        "/api/v1/grades", json={"name": f"Grado-gal-{secrets.token_hex(4)}", "order": 1}
    )
    grade_id = grade_response.json()["id"]
    course_response = await client.post(
        "/api/v1/courses",
        json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
    )
    return course_response.json()["id"]


def _fake_png(marker: bytes = b"contenido") -> bytes:
    return b"\x89PNG\r\n\x1a\n" + marker


async def test_padre_cannot_create_album(client: AsyncClient) -> None:
    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    response = await client.post(
        "/api/v1/albums", json={"name": "Fiesta", "privacy": "SOLO_PADRES"}
    )

    assert response.status_code == 403


async def test_create_album_requires_course_ids_for_scoped_privacy(client: AsyncClient) -> None:
    await _as_director(client)

    response = await client.post(
        "/api/v1/albums", json={"name": "Salida", "privacy": "CURSOS_ESPECIFICOS"}
    )

    assert response.status_code == 422


async def test_create_album_and_upload_photo(client: AsyncClient) -> None:
    await _as_director(client)

    album_response = await client.post(
        "/api/v1/albums", json={"name": "Día del niño", "privacy": "SOLO_PADRES"}
    )
    assert album_response.status_code == 201
    album_id = album_response.json()["id"]

    upload_response = await client.post(
        f"/api/v1/albums/{album_id}/media",
        files={"file": ("foto.png", _fake_png(), "image/png")},
    )
    assert upload_response.status_code == 201
    assert upload_response.json()["media_type"] == "FOTO"

    list_response = await client.get(f"/api/v1/albums/{album_id}/media")
    assert len(list_response.json()) == 1


async def test_rejects_invalid_photo_content(client: AsyncClient) -> None:
    await _as_director(client)
    album_id = (
        await client.post("/api/v1/albums", json={"name": "Otro álbum", "privacy": "SOLO_PADRES"})
    ).json()["id"]

    response = await client.post(
        f"/api/v1/albums/{album_id}/media",
        files={"file": ("nota.txt", b"esto no es una foto", "image/png")},
    )

    assert response.status_code == 400


async def test_download_url_roundtrip_for_public_album(client: AsyncClient) -> None:
    await _as_director(client)
    album_id = (
        await client.post("/api/v1/albums", json={"name": "Público", "privacy": "PUBLICO"})
    ).json()["id"]
    content = _fake_png(b"contenido-unico")
    media_id = (
        await client.post(
            f"/api/v1/albums/{album_id}/media",
            files={"file": ("foto.png", content, "image/png")},
        )
    ).json()["id"]

    url_response = await client.get(f"/api/v1/albums/{album_id}/media/{media_id}/download-url")
    assert url_response.status_code == 200
    download_path = url_response.json()["url"]

    download_response = await client.get(download_path)
    assert download_response.status_code == 200
    assert download_response.content == content
    assert download_response.headers["content-type"] == "image/png"


async def test_invalid_media_download_token_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/media/download/not-a-real-token")

    assert response.status_code == 404


async def test_padre_without_guardian_sees_only_public_albums(client: AsyncClient) -> None:
    await _as_director(client)
    public_id = (
        await client.post("/api/v1/albums", json={"name": "Público 2", "privacy": "PUBLICO"})
    ).json()["id"]
    solo_padres_id = (
        await client.post(
            "/api/v1/albums", json={"name": "Solo padres 2", "privacy": "SOLO_PADRES"}
        )
    ).json()["id"]

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")

    ids = {a["id"] for a in (await client.get("/api/v1/albums")).json()}
    assert public_id in ids
    assert solo_padres_id not in ids

    assert (await client.get(f"/api/v1/albums/{public_id}")).status_code == 200
    assert (await client.get(f"/api/v1/albums/{solo_padres_id}")).status_code == 404


async def test_album_scoped_to_courses_only_visible_to_linked_padre(client: AsyncClient) -> None:
    await _as_director(client)
    course_id = await _setup_year_and_course(client)

    scoped_id = (
        await client.post(
            "/api/v1/albums",
            json={
                "name": "Fotos del curso",
                "privacy": "CURSOS_ESPECIFICOS",
                "course_ids": [course_id],
            },
        )
    ).json()["id"]

    unrelated_padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, unrelated_padre, "Pass1234!")

    assert (await client.get(f"/api/v1/albums/{scoped_id}")).status_code == 404
    ids = {a["id"] for a in (await client.get("/api/v1/albums")).json()}
    assert scoped_id not in ids
