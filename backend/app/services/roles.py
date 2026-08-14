from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import Role, User
from app.repositories import roles as roles_repo
from app.services.audit import record_audit_event

# El permiso que le da a un rol la capacidad de gestionar usuarios y roles.
# Si un cambio dejara el sistema sin ningún rol con este permiso, nadie
# podría volver a gestionar cuentas ni deshacer el propio cambio.
PROTECTED_PERMISSION = "users:manage"


class RoleServiceError(Exception):
    pass


class InvalidPermissionCodeError(RoleServiceError):
    pass


class LastManagerRoleError(RoleServiceError):
    pass


async def update_role_permissions(
    db: AsyncSession,
    *,
    role: Role,
    permission_codes: list[str],
    actor: User,
    ip_address: str | None,
) -> Role:
    codes = set(permission_codes)
    resolved = await roles_repo.list_by_codes(db, list(codes))
    if len(resolved) != len(codes):
        unknown = codes - {p.code for p in resolved}
        raise InvalidPermissionCodeError(
            f"Códigos de permiso desconocidos: {', '.join(sorted(unknown))}"
        )

    if PROTECTED_PERMISSION not in codes:
        has_other_manager = await roles_repo.any_other_role_has_permission(
            db, exclude_role_id=role.id, code=PROTECTED_PERMISSION
        )
        if not has_other_manager:
            raise LastManagerRoleError(
                "Este cambio dejaría el sistema sin ningún rol con "
                f"'{PROTECTED_PERMISSION}' — nadie podría volver a gestionar "
                "usuarios o roles."
            )

    old_codes = sorted(p.code for p in role.permissions)
    role.permissions = resolved
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        action="role_permissions_updated",
        resource_type="role",
        resource_id=role.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"role": role.name, "old": old_codes, "new": sorted(codes)},
    )
    return role
