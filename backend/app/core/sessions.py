import json
import secrets
from datetime import UTC, datetime

from redis.asyncio import Redis

SESSION_KEY_PREFIX = "session:"
USER_SESSIONS_KEY_PREFIX = "user_sessions:"


async def create_session(redis: Redis, user_id: int, ttl_seconds: int) -> str:
    """Crea una sesión opaca en Redis (no un JWT): el `session_id` no

    significa nada por sí mismo, solo es válido si existe en Redis. Esto es
    lo que permite revocarla al instante (logout, cambio de contraseña,
    bloqueo de cuenta) sin esperar a que expire — ver ARCHITECTURE.md.
    """
    session_id = secrets.token_urlsafe(32)
    payload = {"user_id": user_id, "created_at": datetime.now(UTC).isoformat()}

    session_key = f"{SESSION_KEY_PREFIX}{session_id}"
    user_sessions_key = f"{USER_SESSIONS_KEY_PREFIX}{user_id}"

    await redis.set(session_key, json.dumps(payload), ex=ttl_seconds)
    await redis.sadd(user_sessions_key, session_id)  # type: ignore[misc]
    await redis.expire(user_sessions_key, ttl_seconds)

    return session_id


async def get_session(redis: Redis, session_id: str) -> dict | None:
    raw = await redis.get(f"{SESSION_KEY_PREFIX}{session_id}")
    return json.loads(raw) if raw is not None else None


async def delete_session(redis: Redis, session_id: str, *, user_id: int | None = None) -> None:
    await redis.delete(f"{SESSION_KEY_PREFIX}{session_id}")
    if user_id is not None:
        await redis.srem(f"{USER_SESSIONS_KEY_PREFIX}{user_id}", session_id)  # type: ignore[misc]


async def delete_all_sessions(redis: Redis, user_id: int) -> None:
    """Revoca todas las sesiones activas de un usuario en todos los

    dispositivos. Se usa en cambio de contraseña y en reseteo de contraseña.
    """
    user_sessions_key = f"{USER_SESSIONS_KEY_PREFIX}{user_id}"
    session_ids = await redis.smembers(user_sessions_key)  # type: ignore[misc]
    if session_ids:
        await redis.delete(*(f"{SESSION_KEY_PREFIX}{sid}" for sid in session_ids))
    await redis.delete(user_sessions_key)
