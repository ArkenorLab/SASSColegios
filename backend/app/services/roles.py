from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import Role, User
from app.repositories import roles as roles_repo
from app.services.audit import record_audit_event

# El permiso que le da a un rol la capacidad de gestionar usuarios y roles.
# Si un cambio dejara a la institución sin ningún rol con este permiso,
# nadie podría volver a gestionar cuentas ni deshacer el propio cambio.
PROTECTED_PERMISSION = "users:manage"

# Permiso exclusivo del rol global SUPERADMIN (Fase 33) — nunca asignado a
# ningún rol por institución, ni siquiera DIRECTOR (que recibe "todos los
# permisos existentes" dinámicamente, ver DEFAULT_ROLE_PERMISSIONS más
# abajo, pero ese universo es "todos los permisos de un tenant", no este).
PLATFORM_PERMISSION = "platform:manage"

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
        "scores:read",
        "events:read",
        "messaging:read",
        "messaging:write",
        "gallery:read",
    ],
    "DOCENTE": [
        "students:read",
        "academic:read",
        "reports:read",
        "reports:write",
        "scores:read",
        "scores:write",
        "events:read",
        "gallery:read",
        "messaging:read",
        "messaging:write",
    ],
    "ESTUDIANTE": [
        "students:read",
        "enrollments:read",
        "scores:read",
        "events:read",
        "gallery:read",
        "reports:read",
        "messaging:read",
        "messaging:write",
    ],
}


class RoleServiceError(Exception):
    pass


class InvalidPermissionCodeError(RoleServiceError):
    pass


class LastManagerRoleError(RoleServiceError):
    pass


def _require_role_institution_id(role: Role) -> int:
    """Estrecha `Role.institution_id` (`int | None`, Fase 33) a `int`.

    Nullable solo para el rol global SUPERADMIN (sin institución) — y
    `update_role_permissions` nunca actúa sobre ese rol: el único llamador
    (`app.api.v1.roles`) resuelve el `role` vía `GET/PUT /roles/{id}` con
    `institution_id` ya no-nulo (`require_institution_id(user)` sobre el
    actor autenticado), así que un `role` de institución siempre lo tiene.
    """
    assert role.institution_id is not None, "Rol de institución sin institution_id."
    return role.institution_id


async def seed_platform_role(db: AsyncSession) -> Role:
    """Crea (idempotente) el rol SUPERADMIN, global — sin institución.

    A diferencia de `seed_default_roles`, esto se corre UNA sola vez para
    toda la plataforma (no una vez por institución): un Super Admin
    gestiona instituciones, no pertenece a ninguna. Se llama solo desde
    `scripts/seed.py` — no existe (ni debe existir) un endpoint que cree
    este rol, para que nunca se pueda crear un Super Admin nuevo desde la
    API.
    """
    role = await roles_repo.get_global_by_name(db, "SUPERADMIN")
    if role is None:
        role = Role(name="SUPERADMIN", institution_id=None)
        db.add(role)
        await db.flush()
        role = await roles_repo.get_global_by_id(db, role.id)
        assert role is not None
    role.permissions = await roles_repo.list_by_codes(db, [PLATFORM_PERMISSION])
    await db.flush()
    return role


async def seed_default_roles(db: AsyncSession, institution_id: int) -> None:
    """Crea (idempotente) los 4 roles por defecto + sus permisos para una

    institución — usado tanto por `scripts/seed.py` (institución inicial)
    como por `app.services.institutions.request_institution_signup`
    (cada institución nueva que se da de alta).
    """
    # `PLATFORM_PERMISSION` queda excluido a propósito: es exclusivo del
    # rol global SUPERADMIN (Fase 33), nunca de un DIRECTOR de un tenant,
    # aunque técnicamente sea "un permiso más" en el catálogo — sin este
    # filtro, cualquier institución nueva le daría a su Director acceso a
    # gestionar la plataforma completa.
    all_permissions = await roles_repo.list_all_permissions(db)
    director_codes = [p.code for p in all_permissions if p.code != PLATFORM_PERMISSION]
    role_codes = {"DIRECTOR": director_codes, **DEFAULT_ROLE_PERMISSIONS}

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
            institution_id=_require_role_institution_id(role),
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
