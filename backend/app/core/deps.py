from collections.abc import Callable, Coroutine

from fastapi import Cookie, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis_client
from app.core.sessions import get_session
from app.db.enums import UserStatus
from app.db.models import User
from app.db.session import get_db
from app.repositories import users as users_repo
from app.services.authorization import role_has_permission

SESSION_COOKIE_NAME = "session_id"


async def get_current_user(
    session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis_client),
) -> User:
    if session_id is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "No autenticado.")

    session_data = await get_session(redis, session_id)
    if session_data is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión inválida o expirada.")

    # Con el rol precargado: casi todo lo que consume `get_current_user`
    # aguas abajo (scoping por rol, RBAC) lo necesita, y no hacerlo así
    # produce un `MissingGreenlet` en cuanto algo lea `user.role` más tarde.
    user = await users_repo.get_by_id_with_role(db, session_data["user_id"])
    # Revalidar el estado contra la DB en cada request (no solo confiar en la
    # sesión de Redis): una cuenta bloqueada/desactivada pierde acceso de
    # inmediato, no cuando la sesión expire por su cuenta.
    if user is None or user.status != UserStatus.ACTIVO:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Cuenta no disponible.")

    return user


async def get_current_active_user(user: User = Depends(get_current_user)) -> User:
    if user.must_change_password:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Debe cambiar su contraseña antes de continuar."
        )
    return user


def require_institution_id(user: User) -> int:
    """Estrecha `User.institution_id` (`int | None`, Fase 33) a `int`.

    Nullable solo existe para el Super Admin de plataforma (rol
    SUPERADMIN, sin institución) — y ese rol solo tiene el permiso
    `platform:manage` (ver `app.services.roles`), nunca uno de dominio
    (`students:read`, `payments:write`, etc.). Cualquier `user` que ya
    pasó `require_permission(<código de dominio>)` para llegar a este
    punto es, por construcción, una cuenta de institución (Director/
    Docente/Padre/Estudiante) y siempre tiene `institution_id`. El
    `assert` deja esa garantía explícita en vez de solo asumirla — si
    algún día un rol de dominio le diera `platform:manage` por error,
    esto revienta ruidosamente en vez de filtrar datos con
    `institution_id=None` en silencio.
    """
    assert user.institution_id is not None, "Endpoint de dominio sin institution_id."
    return user.institution_id


def require_permission(code: str) -> Callable[..., Coroutine[None, None, User]]:
    """Dependencia RBAC: exige que el rol del usuario tenga el permiso `code`.

    Se evalúa contra la base de datos en cada request (ver
    `app.services.authorization`), nunca contra un valor cacheado en el
    frontend o en la sesión.
    """

    async def dependency(
        user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        if not await role_has_permission(db, user.role_id, code):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tiene permiso para esta acción.")
        return user

    return dependency
