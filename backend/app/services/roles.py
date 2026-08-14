from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import Role, User
from app.repositories import roles as roles_repo
from app.services.audit import record_audit_event

# El permiso que le da a un rol la capacidad de gestionar usuarios y roles.
# Si un cambio dejara a la institución sin ningún rol con este permiso,
# nadie podría volver a gestionar cuentas ni deshacer el propio cambio.
PROTECTED_PERMISSION = "users:manage"

# Catálogo de roles por defecto para una institución nueva (Fase 25 — cada
# institución clona su propio juego al darse de alta, ver
# `seed_default_roles`). DIRECTOR no aparece acá: siempre recibe TODOS los
# permisos existentes en el catálogo global de `Permission`, resuelto en
# tiempo real en vez de una lista fija, así que un permiso nuevo que se
# agregue al sistema queda disponible para cualquier Director sin tener
# que tocar esta lista.
DEFAULT_ROLE_PERMISSIONS: dict[str, list[str]] = {
    "PADRE": [
        "students:read",
        "guardians:read_self",
        "guardians:write_self",
        "academic:read",
        "enrollments:read",
        "payments:read",
        "reports:read",
        "events:read",
        "messaging:read",
        "messaging:write",
        "gallery:read",
    ],
    "DOCENTE": ["students:read", "reports:read", "reports:write", "events:read", "gallery:read"],
    "ESTUDIANTE": ["reports:read"],
}


class RoleServiceError(Exception):
    pass


class InvalidPermissionCodeError(RoleServiceError):
    pass


class LastManagerRoleError(RoleServiceError):
    pass


async def seed_default_roles(db: AsyncSession, institution_id: int) -> None:
    """Crea (idempotente) los 4 roles por defecto + sus permisos para una

    institución — usado tanto por `scripts/seed.py` (institución inicial)
    como por `app.services.institutions.request_institution_signup`
    (cada institución nueva que se da de alta).
    """
    all_permissions = await roles_repo.list_all_permissions(db)
    role_codes = {"DIRECTOR": [p.code for p in all_permissions], **DEFAULT_ROLE_PERMISSIONS}

    for role_name, codes in role_codes.items():
        role = await roles_repo.get_by_name(db, role_name, institution_id)
        if role is None:
            role = Role(name=role_name, institution_id=institution_id)
            db.add(role)
            await db.flush()
            role = await roles_repo.get_by_id(db, role.id, institution_id)
            assert role is not None
        role.permissions = await roles_repo.list_by_codes(db, codes)
    await db.flush()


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
            db,
            exclude_role_id=role.id,
            code=PROTECTED_PERMISSION,
            institution_id=role.institution_id,
        )
        if not has_other_manager:
            raise LastManagerRoleError(
                "Este cambio dejaría a la institución sin ningún rol con "
                f"'{PROTECTED_PERMISSION}' — nadie podría volver a gestionar "
                "usuarios o roles."
            )

    old_codes = sorted(p.code for p in role.permissions)
    role.permissions = resolved
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=role.institution_id,
        action="role_permissions_updated",
        resource_type="role",
        resource_id=role.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"role": role.name, "old": old_codes, "new": sorted(codes)},
    )
    return role
