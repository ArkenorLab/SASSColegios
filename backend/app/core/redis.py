from functools import lru_cache

from redis.asyncio import Redis

from app.core.config import get_settings


@lru_cache
def get_redis_client() -> Redis:
    """Cliente Redis compartido (pool de conexiones interno), reutilizado en

    toda la app vía `Depends(get_redis_client)` — nunca abrir una conexión
    nueva por request.
    """
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)
