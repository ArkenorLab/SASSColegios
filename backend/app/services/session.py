"""Servicio de sesiones opacas en Redis.

La sesión se almacena en Redis con TTL. El cliente recibe un token de sesión
(opaco) y lo envía en una cookie httpOnly/Secure/SameSite=Lax. El JWT no se
guarda en el navegador, lo que permite revocación instantánea (logout, cambio
de contraseña, bloqueo de cuenta).
"""

from typing import Any

from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.security import utc_now

settings = get_settings()

SESSION_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 días
SESSION_PREFIX = "sess:"
ACTIVATION_PREFIX = "act:"
RESET_PREFIX = "pwd_reset:"


class SessionService:
    """Gestión de sesiones opacas en Redis."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def create(
        self,
        token: str,
        user_id: int,
        email: str,
        role: str,
        institution_id: int,
        must_change_password: bool,
        ttl_seconds: int = SESSION_TTL_SECONDS,
    ) -> None:
        """Guarda una sesión en Redis con TTL."""
        key = f"{SESSION_PREFIX}{token}"
        payload = {
            "user_id": str(user_id),
            "email": email,
            "role": role,
            "institution_id": str(institution_id),
            "must_change_password": str(must_change_password),
            "created_at": utc_now().isoformat(),
        }
        await self._redis.hset(key, mapping=payload)
        await self._redis.expire(key, ttl_seconds)

    async def get(self, token: str) -> dict[str, str] | None:
        """Retorna los datos de la sesión si existe y no ha expirado."""
        key = f"{SESSION_PREFIX}{token}"
        data = await self._redis.hgetall(key)
        if not data:
            return None
        return {k.decode() if isinstance(k, bytes) else k: v.decode() if isinstance(v, bytes) else v for k, v in data.items()}

    async def delete(self, token: str) -> None:
        """Elimina una sesión (logout)."""
        key = f"{SESSION_PREFIX}{token}"
        await self._redis.delete(key)

    async def extend(self, token: str, ttl_seconds: int = SESSION_TTL_SECONDS) -> None:
        """Extiende el TTL de una sesión."""
        key = f"{SESSION_PREFIX}{token}"
        await self._redis.expire(key, ttl_seconds)

    # ── Activation tokens (un solo uso, con expiración) ──
    async def store_activation(self, token: str, user_id: int, ttl_seconds: int = 60 * 60 * 24) -> None:
        """Guarda un token de activación de cuenta en Redis."""
        key = f"{ACTIVATION_PREFIX}{token}"
        await self._redis.set(key, str(user_id), ex=ttl_seconds)

    async def consume_activation(self, token: str) -> int | None:
        """Consume y retorna el user_id asociado al token de activación, o None si ya fue usado/expiró."""
        key = f"{ACTIVATION_PREFIX}{token}"
        user_id = await self._redis.getdel(key)
        if user_id is None:
            return None
        return int(user_id.decode() if isinstance(user_id, bytes) else user_id)

    # ── Password reset tokens ──
    async def store_reset(self, token: str, user_id: int, ttl_seconds: int = 60 * 30) -> None:
        """Guarda un token de restablecimiento de contraseña en Redis."""
        key = f"{RESET_PREFIX}{token}"
        await self._redis.set(key, str(user_id), ex=ttl_seconds)

    async def consume_reset(self, token: str) -> int | None:
        """Consume y retorna el user_id asociado al token de reset, o None si ya fue usado/expiró."""
        key = f"{RESET_PREFIX}{token}"
        user_id = await self._redis.getdel(key)
        if user_id is None:
            return None
        return int(user_id.decode() if isinstance(user_id, bytes) else user_id)