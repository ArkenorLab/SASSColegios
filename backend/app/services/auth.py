from datetime import UTC, datetime, timedelta

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.core.sessions import create_session, delete_all_sessions, delete_session
from app.core.tokens import generate_token, verify_token
from app.db.enums import AuditResult, InstitutionStatus, UserStatus
from app.db.models import User
from app.infrastructure.email import get_email_sender
from app.repositories import users as users_repo
from app.services.audit import record_audit_event

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
SESSION_TTL_SECONDS = 12 * 60 * 60
REMEMBER_ME_TTL_SECONDS = 30 * 24 * 60 * 60
PASSWORD_RESET_SALT = "password-reset"
PASSWORD_RESET_TTL_SECONDS = 60 * 60


class AuthError(Exception):
    """Error de autenticación con un mensaje seguro para mostrar al usuario."""


class AccountLockedError(AuthError):
    pass


class InstitutionSuspendedError(AuthError):
    pass


async def authenticate(
    db: AsyncSession,
    redis: Redis,
    *,
    email: str,
    password: str,
    remember_me: bool,
    ip_address: str | None,
) -> tuple[User, str]:
    user = await users_repo.get_by_email(db, email)

    if user is not None and user.locked_until is not None and user.locked_until > datetime.now(UTC):
        await record_audit_event(
            db,
            user_id=user.id,
            institution_id=user.institution_id,
            action="login",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip_address,
            result=AuditResult.FALLO,
            extra={"reason": "cuenta_bloqueada"},
        )
        raise AccountLockedError("Cuenta bloqueada temporalmente por múltiples intentos fallidos.")

    # Institución suspendida (Fase 33 — Super Admin de plataforma): se
    # revisa antes de validar la contraseña, mismo criterio que el bloqueo
    # de cuenta de arriba (el estado de la cuenta/institución se resuelve
    # antes que las credenciales). Un Super Admin no tiene institución
    # (`user.institution is None`), así que nunca cae en esta rama.
    if (
        user is not None
        and user.institution is not None
        and user.institution.status == (InstitutionStatus.SUSPENDIDA)
    ):
        await record_audit_event(
            db,
            user_id=user.id,
            institution_id=user.institution_id,
            action="login",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip_address,
            result=AuditResult.FALLO,
            extra={"reason": "institucion_suspendida"},
        )
        raise InstitutionSuspendedError(
            "Esta institución está suspendida. Contacta al administrador de la plataforma."
        )

    valid = (
        user is not None
        and user.status == UserStatus.ACTIVO
        and verify_password(password, user.password_hash)
    )

    if not valid:
        if user is not None:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = datetime.now(UTC) + timedelta(minutes=LOCKOUT_MINUTES)
        await record_audit_event(
            db,
            user_id=user.id if user else None,
            # Sin institución posible cuando el correo no corresponde a
            # ninguna cuenta de ningún tenant (Fase 25 — ver
            # `app.services.audit.record_audit_event`).
            institution_id=user.institution_id if user else None,
            action="login",
            resource_type="user",
            resource_id=user.id if user else None,
            ip_address=ip_address,
            result=AuditResult.FALLO,
            extra={"reason": "credenciales_invalidas", "email": None if user else email},
        )
        # Mensaje genérico a propósito: no revelar si el correo existe.
        raise AuthError("Correo o contraseña incorrectos.")

    assert user is not None  # `valid` solo es True cuando user no es None
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(UTC)
    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="login",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )

    ttl = REMEMBER_ME_TTL_SECONDS if remember_me else SESSION_TTL_SECONDS
    session_id = await create_session(redis, user.id, ttl)
    return user, session_id


async def logout(
    redis: Redis,
    db: AsyncSession,
    *,
    session_id: str,
    user_id: int,
    institution_id: int | None,
    ip_address: str | None,
) -> None:
    await delete_session(redis, session_id, user_id=user_id)
    await record_audit_event(
        db,
        user_id=user_id,
        institution_id=institution_id,
        action="logout",
        resource_type="user",
        resource_id=user_id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )


async def change_password(
    db: AsyncSession,
    redis: Redis,
    *,
    user: User,
    current_password: str,
    new_password: str,
    ip_address: str | None,
) -> None:
    if not verify_password(current_password, user.password_hash):
        await record_audit_event(
            db,
            user_id=user.id,
            institution_id=user.institution_id,
            action="change_password",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip_address,
            result=AuditResult.FALLO,
            extra={"reason": "contrasena_actual_incorrecta"},
        )
        raise AuthError("La contraseña actual no es correcta.")

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    # Cambiar la contraseña invalida TODAS las sesiones activas (incluida la
    # actual): si una cuenta estaba comprometida, esto corta el acceso ya
    # mismo en cualquier dispositivo — ver SECURITY.md.
    await delete_all_sessions(redis, user.id)
    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="change_password",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )


async def request_password_reset(db: AsyncSession, *, email: str, ip_address: str | None) -> None:
    user = await users_repo.get_by_email(db, email)
    if user is None:
        # No revelar si el correo existe o no.
        return

    token = generate_token({"user_id": user.id}, salt=PASSWORD_RESET_SALT)
    await get_email_sender().send(
        to=user.email,
        subject="Recuperación de contraseña — Happy Face",
        body=f"Usa este token para restablecer tu contraseña (vence en 1 hora): {token}",
    )
    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="password_reset_requested",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )


async def reset_password(
    db: AsyncSession, redis: Redis, *, token: str, new_password: str, ip_address: str | None
) -> None:
    payload = verify_token(
        token, salt=PASSWORD_RESET_SALT, max_age_seconds=PASSWORD_RESET_TTL_SECONDS
    )
    if payload is None:
        raise AuthError("El enlace de recuperación no es válido o venció.")

    user = await users_repo.get_by_id(db, payload["user_id"])
    if user is None:
        raise AuthError("El enlace de recuperación no es válido o venció.")

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    user.failed_login_attempts = 0
    user.locked_until = None
    await delete_all_sessions(redis, user.id)
    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="password_reset_completed",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
