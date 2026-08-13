from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import roles as roles_repo
from app.schemas.rbac import RolePublic

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("", response_model=list[RolePublic])
async def list_roles(
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> list[RolePublic]:
    roles = await roles_repo.list_all(db)
    return [RolePublic.from_model(r) for r in roles]
