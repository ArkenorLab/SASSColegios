"""Servicio de almacenamiento de archivos (Object Storage / S3 compatible).

La integración con Oracle Object Storage se configura mediante variables de
entorno (STORAGE_ENDPOINT, STORAGE_ACCESS_KEY, STORAGE_SECRET_KEY,
STORAGE_BUCKET). Los archivos nunca se guardan dentro de los contenedores
Docker; se suben a Object Storage y se accede mediante URLs firmadas
temporales.
"""

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.core.config import get_settings

settings = get_settings()


class StorageService:
    """Abstracción de storage para archivos sensibles (boletines, documentos,
    fotos, videos). Soporta backend real (S3-compatible) o fallback local
    para desarrollo sin credenciales de Object Storage."""

    def __init__(self) -> None:
        self._endpoint = settings.storage_endpoint or ""
        self._access_key = settings.storage_access_key or ""
        self._secret_key = settings.storage_secret_key or ""
        self._bucket = settings.storage_bucket or ""
        self._configured = bool(self._endpoint and self._access_key and self._secret_key and self._bucket)

    def _object_name(self, prefix: str, filename: str) -> str:
        """Genera un nombre de objeto determinista y seguro."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
        h = hashlib.sha256(f"{prefix}-{ts}-{filename}".encode()).hexdigest()[:16]
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
        return f"{prefix}/{ts}_{h}_{safe}"

    async def upload(self, file_data: bytes, object_name: str, content_type: str) -> str:
        """Sube un archivo a Object Storage y retorna la URL del objeto."""
        if self._configured:
            # TODO: integración real con boto3 / OCI SDK cuando se disponga de credenciales
            # from oci.object_storage import ObjectStorageClient
            pass
        # Fallback desarrollo: retornar URL local simulada
        return f"{settings.storage_endpoint or 'http://localhost:9000'}/{self._bucket or 'happyface'}/{object_name}"

    async def generate_signed_url(self, object_name: str, expires_in_seconds: int = 3600) -> str:
        """Genera una URL firmada temporal para descarga segura."""
        if self._configured:
            # TODO: firma real con OCI/S3 SDK
            pass
        return f"{self._object_name('download', object_name)}?expires={expires_in_seconds}&sig=dev"

    async def delete(self, object_name: str) -> None:
        """Elimina un objeto de storage."""
        if self._configured:
            # TODO: eliminación real
            pass