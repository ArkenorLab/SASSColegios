"""Dependencias de FastAPI para la API: DB, Redis, sesión y servicios."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import select, selectinload

from app.core.config import get_settings
from app.db.models import User
from app.db.session import get_db
from app.services.auth import AuthService
from app.services.session import SessionService

settings = get_settings()


async def get_redis() -> Redis:
    """Crea un cliente Redis a partir de la configuración."""
    redis = Redis.from_url(settings.redis_url)
    try:
        yield redis
    finally:
        await redis.aclose()


async def get_session_token(session_token: str | None = Cookie(None)) -> str | None:
    """Extrae el token de sesión de la cookie."""
    return session_token


async def get_auth_service(
    db: AsyncSession = Depends(get_db),  # noqa: B008
    redis: Redis = Depends(get_redis),  # noqa: B008
) -> AuthService:
    """Crea una instancia de AuthService con DB y Redis."""
    return AuthService(db=db, redis=redis)


async def get_session_service(
    redis: Redis = Depends(get_redis),  # noqa: B008
) -> SessionService:
    """Crea una instancia de SessionService con Redis."""
    return SessionService(redis=redis)


async def get_current_user(
    session_token: str | None = Cookie(None),
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> User | None:
    """Retorna el usuario autenticado a partir de la cookie de sesión, o None."""
    return await auth_service.get_current_user(session_token)


async def require_auth(
    current_user: User | None = Depends(get_current_user),  # noqa: B008
) -> User:
    """Retorna el usuario autenticado o lanza 401."""
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
        )
    return current_user


def require_permission(permission_name: str) -> Callable:
    """Factory de dependencia: requiere que el usuario tenga un permiso específico."""

    async def dependency(
        current_user: User = Depends(require_auth),  # noqa: B008
        auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
    ) -> User:
        # Recargar usuario con rol y permisos
        result = await auth_service._db.execute(
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(User.role.role_permissions)
                .selectinload("permission")
            )
            .where(User.id == current_user.id)
        )
        user = result.scalar_one()
        permission_names = {
            rp.permission.name for rp in user.role.role_permissions
        }
        if permission_name not in permission_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permiso requerido: {permission_name}",
            )
        return user

    return dependency


# Tipos anotados para usar en endpoints
DBSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis)]
SessionToken = Annotated[str | None, Cookie(None)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]
CurrentUser = Annotated[User | None, Depends(get_current_user)]
AuthenticatedUser = Annotated[User, Depends(require_auth)]

# Dependencias predefinidas por permiso (evita B008 en endpoints)
RequireStudentsRead = Annotated[User, Depends(require_permission("students:read"))]
RequireStudentsWrite = Annotated[User, Depends(require_permission("students:write"))]
RequireGuardiansRead = Annotated[User, Depends(require_permission("guardians:read"))]
RequireGuardiansWrite = Annotated[User, Depends(require_permission("guardians:write"))]
RequireCoursesRead = Annotated[User, Depends(require_permission("courses:read"))]
RequireCoursesWrite = Annotated[User, Depends(require_permission("courses:write"))]
RequireEnrollmentsRead = Annotated[User, Depends(require_permission("enrollments:read"))]
RequireEnrollmentsWrite = Annotated[User, Depends(require_permission("enrollments:write"))]
RequirePaymentsRead = Annotated[User, Depends(require_permission("payments:read"))]
RequirePaymentsWrite = Annotated[User, Depends(require_permission("payments:write"))]
RequireReportsRead = Annotated[User, Depends(require_permission("reports:read"))]
RequireReportsWrite = Annotated[User, Depends(require_permission("reports:write"))]
RequireEventsRead = Annotated[User, Depends(require_permission("events:read"))]
RequireEventsWrite = Annotated[User, Depends(require_permission("events:write"))]
RequireMessagesRead = Annotated[User, Depends(require_permission("messages:read"))]
RequireMessagesWrite = Annotated[User, Depends(require_permission("messages:write"))]
RequireGalleryRead = Annotated[User, Depends(require_permission("gallery:read"))]
RequireGalleryWrite = Annotated[User, Depends(require_permission("gallery:write"))]
RequireUsersWrite = Annotated[User, Depends(require_permission("users:write"))]