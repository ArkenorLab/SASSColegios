from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.core.tokens import generate_token, verify_token
from app.db.enums import AuditResult, UserStatus
from app.db.models import User
from app.infrastructure.email import get_email_sender
from app.repositories import roles as roles_repo
from app.repositories import users as users_repo
from app.services.audit import record_audit_event

STAFF_ACTIVATION_SALT = "staff-account-activation"
STAFF_ACTIVATION_TTL_SECONDS = 48 * 60 * 60

# Nunca PADRE (tiene su propio flujo de alta vía Guardian — ver
# app.services.guardians, sección 4 del requerimiento: la cuenta de un
# acudiente siempre nace de un vínculo real con un estudiante, nunca de una
# invitación directa) ni ESTUDIANTE (sin flujo de alta propio todavía).
INVITABLE_ROLES = {"DIRECTOR", "DOCENTE"}


class UserServiceError(Exception):
    pass


class InvalidRoleError(UserServiceError):
    pass


class AccountAlreadyExistsError(UserServiceError):
    pass


class InvalidActivationTokenError(UserServiceError):
    pass


class SelfStatusChangeError(UserServiceError):
    pass


class SelfPasswordChangeError(UserServiceError):
    pass


async def invite_staff_user(
    db: AsyncSession,
    *,
    institution_id: int,
    email: str,
    role_name: str,
    actor: User,
    ip_address: str | None,
) -> None:
    if role_name not in INVITABLE_ROLES:
        raise InvalidRoleError(
            f"No se puede invitar directamente el rol {role_name} "
            f"— solo {', '.join(sorted(INVITABLE_ROLES))}."
        )
    if await users_repo.get_by_email(db, email) is not None:
        raise AccountAlreadyExistsError("Ya existe una cuenta con ese correo.")

    role = await roles_repo.get_by_name(db, role_name, institution_id)
    if role is None:
        raise InvalidRoleError(f"Rol desconocido: {role_name}")

    # Igual que la activación de acudientes (app.services.guardians): un
    # enlace de un solo uso para que la persona defina su propia
    # contraseña, nunca una temporal generada por el sistema.
    token = generate_token(
        {"email": email, "role_id": role.id, "institution_id": institution_id},
        salt=STAFF_ACTIVATION_SALT,
    )
    await get_email_sender().send(
        to=email,
        subject="Activa tu cuenta — Happy Face",
        body=f"Usa este enlace de activación para crear tu contraseña (vence en 48 horas): {token}",
    )
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="staff_account_invited",
        resource_type="user",
        resource_id=None,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"email": email, "role": role_name},
    )


async def activate_staff_account(
    db: AsyncSession, *, token: str, password: str, ip_address: str | None
) -> User:
    payload = verify_token(
        token, salt=STAFF_ACTIVATION_SALT, max_age_seconds=STAFF_ACTIVATION_TTL_SECONDS
    )
    if payload is None:
        raise InvalidActivationTokenError("El enlace de activación no es válido o venció.")

    if await users_repo.get_by_email(db, payload["email"]) is not None:
        raise AccountAlreadyExistsError("Ya existe una cuenta con ese correo.")

    user = User(
        institution_id=payload["institution_id"],
        email=payload["email"],
        password_hash=hash_password(password),
        role_id=payload["role_id"],
        status=UserStatus.ACTIVO,
        must_change_password=False,
    )
    db.add(user)
    await db.flush()

    await record_audit_event(
        db,
        user_id=user.id,
        institution_id=user.institution_id,
        action="staff_account_activated",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return user


async def change_user_status(
    db: AsyncSession, *, user: User, target: UserStatus, actor: User, ip_address: str | None
) -> User:
    if user.id == actor.id and target != UserStatus.ACTIVO:
        raise SelfStatusChangeError("No puedes bloquear o desactivar tu propia cuenta.")

    user.status = target
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="user_status_changed",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"target": target.value},
    )
    return user


async def force_password_change(
    db: AsyncSession, *, user: User, actor: User, ip_address: str | None
) -> User:
    """Fuerza a que `user` deba cambiar su contraseña en su próximo request.

    Nunca genera ni conoce una contraseña nueva — solo prende la bandera
    que ya existe desde la Fase 4 (ver `app.core.deps.get_current_active_
    user`); la persona sigue definiendo su propia contraseña, mismo
    principio que el resto de los flujos de activación/recuperación.
    Efecto inmediato sin invalidar la sesión: `get_current_user` recarga
    el usuario desde la base en cada request (no confía en el blob de
    Redis), así que esto aplica desde el siguiente request autenticado de
    esa persona, sin necesitar loguearse de nuevo.
    """
    if user.id == actor.id:
        raise SelfPasswordChangeError(
            "No puedes forzarte el cambio de contraseña a vos mismo — "
            "usa 'Cambiar contraseña' si querés cambiarla ahora."
        )

    user.must_change_password = True
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=actor.institution_id,
        action="user_password_change_forced",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return user
