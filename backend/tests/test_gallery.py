import logging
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


async def test_albums_pagination_orders_by_created_desc_and_reports_total(
    client: AsyncClient,
) -> None:
    """Fase 36: `/albums` pasa de traer todo a paginar de verdad — mismo

    patrón que `test_events.test_events_pagination_orders_by_date_desc_and_
    reports_total`.
    """
    await _as_director(client)
    older_id = (
        await client.post("/api/v1/albums", json={"name": "Paginación A", "privacy": "PUBLICO"})
    ).json()["id"]
    newer_id = (
        await client.post("/api/v1/albums", json={"name": "Paginación B", "privacy": "PUBLICO"})
    ).json()["id"]

    page1 = (await client.get("/api/v1/albums", params={"page": 1, "page_size": 1})).json()
    assert len(page1["items"]) == 1
    assert page1["items"][0]["id"] == newer_id
    assert page1["meta"]["page"] == 1
    assert page1["meta"]["page_size"] == 1
    assert page1["meta"]["total"] >= 2
    assert page1["meta"]["pages"] >= 2

    page2 = (await client.get("/api/v1/albums", params={"page": 2, "page_size": 1})).json()
    assert page2["items"][0]["id"] == older_id


async def test_padre_pagination_total_excludes_albums_they_cannot_see(
    client: AsyncClient,
) -> None:
    """Mismo razonamiento que `test_events.test_padre_pagination_total_

    excludes_events_they_cannot_see`: comparar el `total` del Director
    contra el del PADRE es robusto sin depender de cuántos álbumes ya
    existan de corridas de test anteriores.
    """
    await _as_director(client)
    await client.post(
        "/api/v1/albums", json={"name": "Oculto para paginación", "privacy": "SOLO_PADRES"}
    )
    director_total = (await client.get("/api/v1/albums", params={"page_size": 1})).json()["meta"][
        "total"
    ]

    padre = await create_user(password="Pass1234!", role_name="PADRE")
    await login(client, padre, "Pass1234!")
    padre_total = (await client.get("/api/v1/albums", params={"page_size": 1})).json()["meta"][
        "total"
    ]

    assert padre_total < director_total


async def test_media_pagination_reports_total_and_page_size(client: AsyncClient) -> None:
    await _as_director(client)
    album_id = (
        await client.post("/api/v1/albums", json={"name": "Álbum paginación", "privacy": "PUBLICO"})
    ).json()["id"]
    for marker in (b"foto-1", b"foto-2", b"foto-3"):
        response = await client.post(
            f"/api/v1/albums/{album_id}/media",
            files={"file": ("foto.png", _fake_png(marker), "image/png")},
        )
        assert response.status_code == 201

    page1 = (
        await client.get(f"/api/v1/albums/{album_id}/media", params={"page": 1, "page_size": 2})
    ).json()
    assert len(page1["items"]) == 2
    assert page1["meta"]["total"] == 3
    assert page1["meta"]["pages"] == 2

    page2 = (
        await client.get(f"/api/v1/albums/{album_id}/media", params={"page": 2, "page_size": 2})
    ).json()
    assert len(page2["items"]) == 1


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
    assert len(list_response.json()["items"]) == 1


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


async def test_estudiante_never_sees_solo_padres_but_sees_own_course_albums(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """Mismo razonamiento que

    `test_events.test_estudiante_never_sees_solo_padres_but_sees_own_
    course_events`: `SOLO_PADRES` nunca es visible para un ESTUDIANTE
    (Fase 38), sin importar su matrícula.
    """
    caplog.set_level(logging.INFO)
    await _as_director(client)

    year_id = (await create_academic_year(client))["id"]
    grade_id = (
        await client.post(
            "/api/v1/grades", json={"name": f"Grado-gal-e-{secrets.token_hex(4)}", "order": 1}
        )
    ).json()["id"]
    course_id = (
        await client.post(
            "/api/v1/courses",
            json={"grade_id": grade_id, "academic_year_id": year_id, "name": "A", "capacity": 10},
        )
    ).json()["id"]
    other_course_id = (
        await client.post(
            "/api/v1/courses",
            json={"grade_id": grade_id, "academic_year_id": year_id, "name": "B", "capacity": 10},
        )
    ).json()["id"]

    student_id = (
        await client.post(
            "/api/v1/students",
            json={
                "first_name": "Nico",
                "last_name": "Tobar",
                "birth_date": "2021-01-01",
                "sex": "M",
            },
        )
    ).json()["id"]
    await client.post(
        "/api/v1/enrollments",
        json={"student_id": student_id, "academic_year_id": year_id, "course_id": course_id},
    )

    student_email = f"estudiante-gal-{secrets.token_hex(5)}@example.internal"
    await client.patch(f"/api/v1/students/{student_id}", json={"email": student_email})
    await client.post(f"/api/v1/students/{student_id}/create-account")
    token_line = next(line for line in reversed(caplog.text.splitlines()) if "[DEV EMAIL]" in line)
    token = token_line.split("vence en 48 horas): ")[-1].strip().rstrip("'\"")
    await client.post(
        "/api/v1/auth/activate-student-account",
        json={"token": token, "password": "ClaveEstudianteG123!"},
    )

    public_id = (
        await client.post("/api/v1/albums", json={"name": "Público G", "privacy": "PUBLICO"})
    ).json()["id"]
    solo_padres_id = (
        await client.post(
            "/api/v1/albums", json={"name": "Solo padres G", "privacy": "SOLO_PADRES"}
        )
    ).json()["id"]
    own_course_album_id = (
        await client.post(
            "/api/v1/albums",
            json={
                "name": "Curso propio G",
                "privacy": "CURSOS_ESPECIFICOS",
                "course_ids": [course_id],
            },
        )
    ).json()["id"]
    other_course_album_id = (
        await client.post(
            "/api/v1/albums",
            json={
                "name": "Otro curso G",
                "privacy": "CURSOS_ESPECIFICOS",
                "course_ids": [other_course_id],
            },
        )
    ).json()["id"]

    login_response = await client.post(
        "/api/v1/auth/login", json={"email": student_email, "password": "ClaveEstudianteG123!"}
    )
    assert login_response.status_code == 200
    assert login_response.json()["role"] == "ESTUDIANTE"

    ids = {a["id"] for a in (await client.get("/api/v1/albums")).json()["items"]}
    assert public_id in ids
    assert own_course_album_id in ids
    assert solo_padres_id not in ids
    assert other_course_album_id not in ids

    assert (await client.get(f"/api/v1/albums/{public_id}")).status_code == 200
    assert (await client.get(f"/api/v1/albums/{own_course_album_id}")).status_code == 200
    assert (await client.get(f"/api/v1/albums/{solo_padres_id}")).status_code == 404
    assert (await client.get(f"/api/v1/albums/{other_course_album_id}")).status_code == 404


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

    ids = {a["id"] for a in (await client.get("/api/v1/albums")).json()["items"]}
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
    ids = {a["id"] for a in (await client.get("/api/v1/albums")).json()["items"]}
    assert scoped_id not in ids
