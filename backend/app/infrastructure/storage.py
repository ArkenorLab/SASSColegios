from pathlib import Path
from typing import Protocol

from app.core.config import get_settings
from app.core.tokens import generate_token

REPORT_DOWNLOAD_SALT = "report-download"
MEDIA_DOWNLOAD_SALT = "media-download"
LOGO_DOWNLOAD_SALT = "logo-download"
MESSAGE_ATTACHMENT_DOWNLOAD_SALT = "message-attachment-download"
DEFAULT_DOWNLOAD_URL_TTL_SECONDS = 600


class FileStorage(Protocol):
    async def save(self, *, key: str, content: bytes) -> None: ...
    async def read(self, *, key: str) -> bytes: ...
    async def generate_download_url(
        self,
        *,
        key: str,
        download_path: str,
        salt: str,
        expires_in: int = DEFAULT_DOWNLOAD_URL_TTL_SECONDS,
    ) -> str: ...


class LocalFileStorage:
    """Adaptador de desarrollo: guarda los archivos en un volumen de Docker,

    nunca dentro de la imagen (ver docker-compose.yml). No es la opción
    recomendada para producción (ver ARCHITECTURE.md/sección 51 del
    requerimiento: Oracle Object Storage) — es lo que se puede implementar
    de verdad hoy, sin credenciales de un proveedor externo. La Fase 16
    reemplaza esto por un adaptador de Object Storage S3-compatible sin
    tocar el código que consume `FileStorage`.
    """

    def __init__(self, base_path: Path) -> None:
        self._base_path = base_path.resolve()

    def _resolve(self, key: str) -> Path:
        # Nunca confiar en el key a ciegas: evita path traversal (ej. "../../etc/passwd").
        resolved = (self._base_path / key).resolve()
        if self._base_path not in resolved.parents and resolved != self._base_path:
            raise ValueError("Ruta de almacenamiento inválida.")
        return resolved

    async def save(self, *, key: str, content: bytes) -> None:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    async def read(self, *, key: str) -> bytes:
        path = self._resolve(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        return path.read_bytes()

    async def generate_download_url(
        self,
        *,
        key: str,
        download_path: str,
        salt: str,
        expires_in: int = DEFAULT_DOWNLOAD_URL_TTL_SECONDS,
    ) -> str:
        # URL temporal y firmada, nunca un path público directo al archivo —
        # ver SECURITY.md. El token es autocontenido: no hace falta ninguna
        # consulta a la base de datos para validarlo en el momento de la
        # descarga, igual que una URL prefirmada real de Object Storage.
        # `salt` distingue el propósito del token (boletín vs. foto de
        # galería) para que uno no sirva para descargar el otro.
        token = generate_token({"key": key}, salt=salt)
        return f"{download_path}/{token}"


def get_file_storage() -> FileStorage:
    settings = get_settings()
    return LocalFileStorage(base_path=Path(settings.storage_local_path))
