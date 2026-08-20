from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.schemas.settings import MoraPolicyPublic, MoraPolicyUpdate
from app.services import settings as settings_service

router = APIRouter(prefix="/settings", tags=["settings"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/mora-policy", response_model=MoraPolicyPublic)
async def get_mora_policy(
    user: User = Depends(require_permission("settings:manage")),
    db: AsyncSession = Depends(get_db),
) -> MoraPolicyPublic:
    policy = await settings_service.get_mora_policy(db, require_institution_id(user))
    return MoraPolicyPublic(**policy)


@router.patch("/mora-policy", response_model=MoraPolicyPublic)
async def update_mora_policy(
    payload: MoraPolicyUpdate,
    request: Request,
    user: User = Depends(require_permission("settings:manage")),
    db: AsyncSession = Depends(get_db),
) -> MoraPolicyPublic:
    policy = await settings_service.update_mora_policy(
        db,
        institution_id=require_institution_id(user),
        grace_days=payload.grace_days,
        actor=user,
        ip_address=_client_ip(request),
    )
    return MoraPolicyPublic(**policy)
