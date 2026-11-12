"""Utilidades de seguridad: hash de contraseñas, tokens seguros y verificación."""

import secrets
from datetime import datetime, timedelta, timezone

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash una contraseña con Argon2."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica una contraseña contra su hash."""
    return pwd_context.verify(plain_password, hashed_password)


def generate_session_token() -> str:
    """Genera un token de sesión opaco y criptográficamente seguro."""
    return secrets.token_urlsafe(48)


def generate_activation_token() -> str:
    """Genera un token de activación de cuenta (un solo uso)."""
    return secrets.token_urlsafe(32)


def utc_now() -> datetime:
    """Retorna la hora actual en UTC con timezone."""
    return datetime.now(timezone.utc)


def utc_future(minutes: int = 30) -> datetime:
    """Retorna una hora futura en UTC."""
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)