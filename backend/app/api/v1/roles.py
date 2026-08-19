from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import roles as roles_repo
from app.schemas.rbac import RolePermissionsUpdate, RolePublic
from app.services import roles as roles_service

router = APIRouter(prefix="/roles", tags=["roles"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("", response_model=list[RolePublic])
async def list_roles(
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> list[RolePublic]:
    roles = await roles_repo.list_all(db, require_institution_id(user))
    return [RolePublic.from_model(r) for r in roles]


@router.put("/{role_id}/permissions", response_model=RolePublic)
async def update_role_permissions(
    role_id: int,
    payload: RolePermissionsUpdate,
    request: Request,
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> RolePublic:
    role = await roles_repo.get_by_id(db, role_id, require_institution_id(user))
    if role is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rol no encontrado.")

    try:
        updated = await roles_service.update_role_permissions(
            db,
            role=role,
            permission_codes=payload.permission_codes,
            actor=user,
            ip_address=_client_ip(request),
        )
    except roles_service.InvalidPermissionCodeError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except roles_service.LastManagerRoleError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return RolePublic.from_model(updated)
