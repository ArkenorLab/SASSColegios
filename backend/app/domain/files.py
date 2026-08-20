MAX_REPORT_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PHOTO_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB — fotos de galería, un poco más grandes
MAX_LOGO_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB — un logo institucional, mucho más chico
MAX_MESSAGE_ATTACHMENT_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB — igual que un boletín

# "Números mágicos" de cada formato — se valida el contenido real del
# archivo, nunca el Content-Type ni la extensión que declara el cliente
# (cualquiera de los dos se puede falsificar). Ver SECURITY.md.
_MAGIC_BYTES: dict[bytes, str] = {
    b"%PDF": "application/pdf",
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
}
_PHOTO_CONTENT_TYPES = {"image/jpeg", "image/png"}


class InvalidFileError(Exception):
    pass


def detect_content_type(content: bytes) -> str:
    for magic, content_type in _MAGIC_BYTES.items():
        if content.startswith(magic):
            return content_type
    raise InvalidFileError("Tipo de archivo no permitido (solo PDF, JPG o PNG).")


def _validate_size(content: bytes, max_size_bytes: int) -> None:
    if not content:
        raise InvalidFileError("El archivo está vacío.")
    if len(content) > max_size_bytes:
        limit_mb = max_size_bytes // (1024 * 1024)
        raise InvalidFileError(f"El archivo supera el tamaño máximo permitido ({limit_mb} MB).")


def validate_report_file(content: bytes) -> str:
    """Valida tamaño y firma real del archivo. Devuelve el content-type

    detectado si es válido.
    """
    _validate_size(content, MAX_REPORT_SIZE_BYTES)
    return detect_content_type(content)


def validate_photo_file(content: bytes) -> str:
    """Igual que `validate_report_file` pero solo para fotos de galería

    (JPG/PNG, nunca PDF) — el video queda fuera de esta fase (Fase 12,
    galería "básica"), ver CHANGELOG.md.
    """
    _validate_size(content, MAX_PHOTO_SIZE_BYTES)
    content_type = detect_content_type(content)
    if content_type not in _PHOTO_CONTENT_TYPES:
        raise InvalidFileError("Tipo de archivo no permitido (solo JPG o PNG).")
    return content_type


def validate_message_attachment_file(content: bytes) -> str:
    """Adjuntos de mensajería (Fase 42, sección 22 del requerimiento) —

    mismo formato permitido que un boletín (PDF/JPG/PNG: un acudiente
    podría querer mandar una foto o un documento escaneado), mismo límite
    de tamaño.
    """
    _validate_size(content, MAX_MESSAGE_ATTACHMENT_SIZE_BYTES)
    return detect_content_type(content)


def validate_logo_file(content: bytes) -> str:
    """Igual que `validate_photo_file` (JPG/PNG, mismo chequeo de magic

    bytes) pero con un límite de tamaño propio, mucho más chico — un logo
    institucional (Fase 29) no necesita el margen de 15MB de una foto de
    galería.
    """
    _validate_size(content, MAX_LOGO_SIZE_BYTES)
    content_type = detect_content_type(content)
    if content_type not in _PHOTO_CONTENT_TYPES:
        raise InvalidFileError("Tipo de archivo no permitido (solo JPG o PNG).")
    return content_type
