from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis_client
from app.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness: el proceso está vivo. No toca dependencias externas."""
    return {"status": "ok"}


@router.get("/ready")
async def ready(
    db: AsyncSession = Depends(get_db), redis: Redis = Depends(get_redis_client)
) -> dict[str, str]:
    """Readiness: valida que las dependencias críticas (DB, Redis) respondan."""
    await db.execute(text("SELECT 1"))
    await redis.ping()
    return {"status": "ready"}
