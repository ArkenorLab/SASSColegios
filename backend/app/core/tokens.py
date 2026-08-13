from typing import Any

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import get_settings


def _serializer(salt: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(get_settings().secret_key, salt=salt)


def generate_token(payload: dict[str, Any], *, salt: str) -> str:
    """Token firmado (no cifrado) con expiración, para enlaces de un solo uso

    (recuperar contraseña, activación de cuenta). `salt` separa espacios de
    uso para que un token de un flujo no sea válido para otro.
    """
    return _serializer(salt).dumps(payload)


def verify_token(token: str, *, salt: str, max_age_seconds: int) -> dict[str, Any] | None:
    try:
        return _serializer(salt).loads(token, max_age=max_age_seconds)
    except (BadSignature, SignatureExpired):
        return None
