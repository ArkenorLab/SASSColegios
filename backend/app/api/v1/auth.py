"""Endpoints de autenticación: login, logout, me, activate, forgot-password, reset-password, change-password."""

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_auth_service, get_redis, get_session_token
from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.auth import (
    ActivateRequest,
    ActivateResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    MeResponse,
    ResetPasswordRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


@router.post("/login", response_model=LoginResponse)
async def login(
    data: LoginRequest,
    response: Response,
    auth_service=Depends(get_auth_service),
) -> LoginResponse:
    """Autentica un usuario y establece la cookie de sesión."""
    result = await auth_service.login(data.email, data.password)

    response.set_cookie(
        key="session_token",
        value=result["session_token"],
        httponly=True,
        secure=not settings.is_development,
        samesite="lax",
        path="/",
        max_age=60 * 60 * 24 * 7,
    )

    return LoginResponse(**result)


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    session_token: str | None = Cookie(None),
    auth_service=Depends(get_auth_service),
) -> LogoutResponse:
    """Invalida la sesión actual y borra la cookie."""
    if session_token:
        await auth_service.logout(session_token)
    response = Response()
    response.delete_cookie(key="session_token", path="/")
    return LogoutResponse(message="Sesión cerrada")


@router.get("/me", response_model=MeResponse)
async def me(
    session_token: str | None = Cookie(None),
    auth_service=Depends(get_auth_service),
) -> MeResponse:
    """Retorna los datos del usuario autenticado."""
    user = await auth_service.get_current_user(session_token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
        )
    return MeResponse(
        user_id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role.name,
        institution_id=user.institution_id,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
    )


@router.post("/activate", response_model=ActivateResponse)
async def activate(
    data: ActivateRequest,
    auth_service=Depends(get_auth_service),
) -> ActivateResponse:
    """Activa una cuenta usando un enlace de activación de un solo uso."""
    await auth_service.activate_account(data.token, data.password)
    return ActivateResponse(message="Cuenta activada correctamente")


@router.post("/forgot-password", status_code=status.HTTP_204_NO_CONTENT)
async def forgot_password(
    data: ForgotPasswordRequest,
    auth_service=Depends(get_auth_service),
) -> None:
    """Solicita restablecimiento de contraseña (no revela si el email existe)."""
    await auth_service.forgot_password(data.email)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    data: ResetPasswordRequest,
    auth_service=Depends(get_auth_service),
) -> None:
    """Restablece la contraseña usando un token de recuperación."""
    await auth_service.reset_password(data.token, data.new_password)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: ChangePasswordRequest,
    session_token: str | None = Cookie(None),
    auth_service=Depends(get_auth_service),
) -> None:
    """Cambia la contraseña del usuario autenticado."""
    user = await auth_service.require_auth(session_token)
    await auth_service.change_password(
        user_id=user.id,
        current_password=data.current_password,
        new_password=data.new_password,
    )