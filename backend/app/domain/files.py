MAX_REPORT_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

# "Números mágicos" de cada formato — se valida el contenido real del
# archivo, nunca el Content-Type ni la extensión que declara el cliente
# (cualquiera de los dos se puede falsificar). Ver SECURITY.md.
_MAGIC_BYTES: dict[bytes, str] = {
    b"%PDF": "application/pdf",
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
}


class InvalidFileError(Exception):
    pass


def detect_content_type(content: bytes) -> str:
    for magic, content_type in _MAGIC_BYTES.items():
        if content.startswith(magic):
            return content_type
    raise InvalidFileError("Tipo de archivo no permitido (solo PDF, JPG o PNG).")


def validate_report_file(content: bytes) -> str:
    """Valida tamaño y firma real del archivo. Devuelve el content-type

    detectado si es válido.
    """
    if not content:
        raise InvalidFileError("El archivo está vacío.")
    if len(content) > MAX_REPORT_SIZE_BYTES:
        limit_mb = MAX_REPORT_SIZE_BYTES // (1024 * 1024)
        raise InvalidFileError(f"El archivo supera el tamaño máximo permitido ({limit_mb} MB).")
    return detect_content_type(content)
