from pathlib import Path

import pytest

from app.core.tokens import verify_token
from app.infrastructure.storage import REPORT_DOWNLOAD_SALT, LocalFileStorage


async def test_save_and_read_roundtrip(tmp_path: Path) -> None:
    storage = LocalFileStorage(base_path=tmp_path)

    await storage.save(key="a/b/c.pdf", content=b"hello world")

    assert await storage.read(key="a/b/c.pdf") == b"hello world"


async def test_read_missing_file_raises(tmp_path: Path) -> None:
    storage = LocalFileStorage(base_path=tmp_path)

    with pytest.raises(FileNotFoundError):
        await storage.read(key="does/not/exist.pdf")


async def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    storage = LocalFileStorage(base_path=tmp_path)

    with pytest.raises(ValueError):
        await storage.save(key="../../etc/passwd", content=b"malicious")


async def test_generate_download_url_produces_verifiable_token(tmp_path: Path) -> None:
    storage = LocalFileStorage(base_path=tmp_path)

    url = await storage.generate_download_url(
        key="reports/1/2/3/v1",
        download_path="/api/v1/reports/download",
        salt=REPORT_DOWNLOAD_SALT,
    )

    assert url.startswith("/api/v1/reports/download/")
    token = url.rsplit("/", 1)[-1]
    payload = verify_token(token, salt=REPORT_DOWNLOAD_SALT, max_age_seconds=600)
    assert payload == {"key": "reports/1/2/3/v1"}


async def test_generate_download_url_supports_a_different_salt_and_path(tmp_path: Path) -> None:
    """Distintos dominios (boletines vs. fotos de galería) usan `download_path`

    y `salt` propios — un token firmado para uno no debe validarse con el
    salt del otro (ver `app.infrastructure.storage.MEDIA_DOWNLOAD_SALT`).
    """
    storage = LocalFileStorage(base_path=tmp_path)

    url = await storage.generate_download_url(
        key="gallery/1/2/abc", download_path="/api/v1/media/download", salt="media-download"
    )

    assert url.startswith("/api/v1/media/download/")
    token = url.rsplit("/", 1)[-1]
    assert verify_token(token, salt=REPORT_DOWNLOAD_SALT, max_age_seconds=600) is None
    assert verify_token(token, salt="media-download", max_age_seconds=600) == {
        "key": "gallery/1/2/abc"
    }
