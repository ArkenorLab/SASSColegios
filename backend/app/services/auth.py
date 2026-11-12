"""Servicio de autenticación: login, logout, activación, recuperación de contraseña."""

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    generate_activation_token,
    generate_session_token,
    hash_password,
    verify_password,
)
from app.db.models import User
from app.services.session import SessionService

settings = get_settings()


class AuthService:
    """Lógica de negocio de autenticación."""

    def __init__(self, db: AsyncSession, redis: Redis) -> None:
        self._db = db
        self._redis = redis
        self._sessions = SessionService(redis)

    # ── Login ──
    async def login(self, email: str, password: str) -> dict[str, Any]:
        """Autentica un usuario y crea una sesión."""
        result = await self._db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cuenta inactiva",
            )

        if user.activated_at is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cuenta no activada. Use el enlace de activación.",
            )

        # Crear sesión
        token = generate_session_token()
        await self._sessions.create(
            token=token,
            user_id=user.id,
            email=user.email,
            role=user.role.name,
            institution_id=user.institution_id,
            must_change_password=user.must_change_password,
        )

        # Actualizar last_login
        user.last_login = datetime.now(timezone.utc)
        await self._db.commit()

        return {
            "session_token": token,
            "user_id": user.id,
            "email": user.email,
            "role": user.role.name,
            "institution_id": user.institution_id,
            "must_change_password": user.must_change_password,
        }

    # ── Logout ──
    async def logout(self, token: str) -> None:
        """Invalida una sesión."""
        await self._sessions.delete(token)

    # ── Get current user from session ──
    async def get_current_user(self, token: str | None) -> User | None:
        """Retorna el usuario autenticado a partir del token de sesión."""
        if not token:
            return None
        session_data = await self._sessions.get(token)
        if not session_data:
            return None
        result = await self._db.execute(select(User).where(User.id == int(session_data["user_id"])))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active:
            return None
        return user

    # ── Require authentication ──
    async def require_auth(self, token: str | None) -> User:
        """Retorna el usuario autenticado o lanza 401."""
        user = await self.get_current_user(token)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No autenticado",
            )
        return user

    # ── Require permission ──
    async def require_permission(self, token: str | None, permission_name: str) -> User:
        """Retorna el usuario si tiene el permiso requerido, o lanza 403."""
        user = await self.require_auth(token)
        # Verificar permiso a través del rol
        result = await self._db.execute(
            select(User)
            .where(User.id == user.id)
        )
        # Cargar rol y permisos
        from sqlalchemy.orm import selectinload
        result = await self._db.execute(
            select(User)
            .options(selectinload(User.role).selectinload(User.role.role_permissions).selectinload("permission"))
            .where(User.id == user.id)
        )
        user = result.scalar_one()
        permission_names = {
            rp.permission.name
            for rp in user.role.role_permissions
        }
        if permission_name not in permission_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permiso requerido: {permission_name}",
            )
        return user

    # ── Activar cuenta ──
    async def activate_account(self, token: str, password: str) -> None:
        """Activa una cuenta usando un token de activación de un solo uso."""
        user_id = await self._sessions.consume_activation(token)
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token de activación inválido o expirado",
            )

        result = await self._db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado",
            )

        user.password_hash = hash_password(password)
        user.activated_at = datetime.now(timezone.utc)
        user.must_change_password = False
        await self._db.commit()

    # ── Solicitud de recuperación de contraseña ──
    async def forgot_password(self, email: str) -> None:
        """Genera un token de restablecimiento y lo almacena en Redis."""
        result = await self._db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None:
            # No revelar si el email existe o no
            return

        token = generate_activation_token()
        await self._sessions.store_reset(token, user.id, ttl_seconds=60 * 30)
        # TODO: enviar email con el token (pendiente integración de email service)

    # ── Restablecer contraseña ──
    async def reset_password(self, token: str, new_password: str) -> None:
        """Restablece la contraseña usando un token de recuperación."""
        user_id = await self._sessions.consume_reset(token)
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token de restablecimiento inválido o expirado",
            )

        result = await self._db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado",
            )

        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        await self._db.commit()

    # ── Cambio de contraseña (usuario autenticado) ──
    async def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        """Cambia la contraseña de un usuario autenticado."""
        result = await self._db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado",
            )

        if not verify_password(current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Contraseña actual incorrecta",
            )

        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        await self._db.commit()