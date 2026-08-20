from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.deps import SESSION_COOKIE_NAME, get_current_user
from app.core.redis import get_redis_client
from app.db.models import User
from app.db.session import get_db
from app.repositories import users as users_repo
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    UserPublic,
)
from app.schemas.guardian import ActivateAccountRequest
from app.schemas.institution import InstitutionBrandingPublic
from app.schemas.user import StaffActivateAccountRequest
from app.schemas.user import UserPublic as StaffAccountPublic
from app.services import auth as auth_service
from app.services import guardians as guardians_service
from app.services import students as students_service
from app.services import users as users_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _set_session_cookie(response: Response, session_id: str, remember_me: bool) -> None:
    settings = get_settings()
    max_age = (
        auth_service.REMEMBER_ME_TTL_SECONDS if remember_me else auth_service.SESSION_TTL_SECONDS
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        max_age=max_age,
        httponly=True,
        secure=not settings.is_development,
        samesite="lax",
        path="/",
    )


async def _to_user_public(user: User) -> UserPublic:
    # `user.institution` es `None` solo para un Super Admin de plataforma
    # (Fase 33, rol SUPERADMIN) — cualquier otra cuenta siempre tiene
    # institución.
    institution = (
        await InstitutionBrandingPublic.from_model(user.institution)
        if user.institution is not None
        else None
    )
    return UserPublic(
        id=user.id,
        email=user.email,
        role=user.role.name,
        must_change_password=user.must_change_password,
        institution=institution,
    )


@router.post("/login", response_model=UserPublic)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis_client),
) -> UserPublic:
    try:
        user, session_id = await auth_service.authenticate(
            db,
            redis,
            email=payload.email,
            password=payload.password,
            remember_me=payload.remember_me,
            ip_address=_client_ip(request),
        )
    except auth_service.AccountLockedError as exc:
        raise HTTPException(status.HTTP_423_LOCKED, str(exc)) from exc
    except auth_service.InstitutionSuspendedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc

    _set_session_cookie(response, session_id, payload.remember_me)

    user_with_role = await users_repo.get_by_id_with_role(db, user.id)
    assert user_with_role is not None
    return await _to_user_public(user_with_role)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis_client),
) -> MessageResponse:
    if session_id is not None:
        await auth_service.logout(
            redis,
            db,
            session_id=session_id,
            user_id=user.id,
            institution_id=user.institution_id,
            ip_address=_client_ip(request),
        )
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return MessageResponse(message="Sesión cerrada.")


@router.get("/me", response_model=UserPublic)
async def me(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> UserPublic:
    user_with_role = await users_repo.get_by_id_with_role(db, user.id)
    assert user_with_role is not None
    return await _to_user_public(user_with_role)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis_client),
) -> MessageResponse:
    try:
        await auth_service.change_password(
            db,
            redis,
            user=user,
            current_password=payload.current_password,
            new_password=payload.new_password,
            ip_address=_client_ip(request),
        )
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return MessageResponse(message="Contraseña actualizada. Vuelve a iniciar sesión.")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    payload: ForgotPasswordRequest, request: Request, db: AsyncSession = Depends(get_db)
) -> MessageResponse:
    await auth_service.request_password_reset(
        db, email=payload.email, ip_address=_client_ip(request)
    )
    return MessageResponse(
        message="Si el correo existe, recibirás instrucciones para recuperar tu contraseña."
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis_client),
) -> MessageResponse:
    try:
        await auth_service.reset_password(
            db,
            redis,
            token=payload.token,
            new_password=payload.new_password,
            ip_address=_client_ip(request),
        )
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return MessageResponse(message="Contraseña restablecida. Ya puedes iniciar sesión.")


@router.post("/activate-account", response_model=MessageResponse)
async def activate_account(
    payload: ActivateAccountRequest, request: Request, db: AsyncSession = Depends(get_db)
) -> MessageResponse:
    """El acudiente define su propia contraseña con el enlace de activación

    que el Director disparó (`POST /guardians/{id}/create-account`) — nunca
    una contraseña temporal generada por el sistema (ver ARCHITECTURE.md).
    """
    try:
        await guardians_service.activate_account(
            db, token=payload.token, password=payload.password, ip_address=_client_ip(request)
        )
    except guardians_service.GuardianServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return MessageResponse(message="Cuenta activada. Ya puedes iniciar sesión.")


@router.post("/activate-student-account", response_model=MessageResponse)
async def activate_student_account(
    payload: ActivateAccountRequest, request: Request, db: AsyncSession = Depends(get_db)
) -> MessageResponse:
    """Equivalente a `/activate-account` pero para la cuenta propia de un

    estudiante (Fase 38), disparada por `POST /students/{id}/create-
    account` — token firmado con un salt distinto al de acudientes/
    personal, para que un token de un tipo de cuenta nunca sirva para
    activar otro.
    """
    try:
        await students_service.activate_account(
            db, token=payload.token, password=payload.password, ip_address=_client_ip(request)
        )
    except students_service.StudentServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return MessageResponse(message="Cuenta activada. Ya puedes iniciar sesión.")


@router.post("/activate-staff-account", response_model=StaffAccountPublic)
async def activate_staff_account(
    payload: StaffActivateAccountRequest, request: Request, db: AsyncSession = Depends(get_db)
) -> StaffAccountPublic:
    """Equivalente a `/activate-account` pero para cuentas de personal

    (DIRECTOR/DOCENTE) invitadas vía `POST /users/invite` — esas cuentas no
    tienen un `Guardian` detrás, así que no pueden reusar ese flujo
    directamente. Mismo principio: la persona define su propia contraseña
    con un enlace de un solo uso, nunca una temporal generada por el sistema.
    """
    try:
        user = await users_service.activate_staff_account(
            db, token=payload.token, password=payload.password, ip_address=_client_ip(request)
        )
    except users_service.UserServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    user_with_role = await users_repo.get_by_id_with_role(db, user.id)
    assert user_with_role is not None
    return StaffAccountPublic.from_model(user_with_role)
