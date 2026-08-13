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

    url = await storage.generate_download_url(key="reports/1/2/3/v1")

    assert url.startswith("/api/v1/reports/download/")
    token = url.rsplit("/", 1)[-1]
    payload = verify_token(token, salt=REPORT_DOWNLOAD_SALT, max_age_seconds=600)
    assert payload == {"key": "reports/1/2/3/v1"}
