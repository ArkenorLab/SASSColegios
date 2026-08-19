from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_permission
from app.db.enums import InstitutionStatus
from app.db.models import User
from app.db.session import get_db
from app.schemas.platform import InstitutionStatusUpdate, PlatformInstitutionPublic
from app.services import platform as platform_service

router = APIRouter(prefix="/platform", tags=["platform"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/institutions", response_model=list[PlatformInstitutionPublic])
async def list_institutions(
    user: User = Depends(require_permission("platform:manage")),
    db: AsyncSession = Depends(get_db),
) -> list[PlatformInstitutionPublic]:
    """Único endpoint del sistema que lista instituciones sin filtrar por

    `institution_id` — reservado al rol SUPERADMIN de plataforma (Fase
    33), nunca alcanzable por un Director (que no tiene `platform:manage`
    ni podría tenerlo, ver `app.services.roles.seed_default_roles`).
    """
    return await platform_service.list_institutions_with_directors(db)


@router.post("/institutions/{institution_id}/status", response_model=PlatformInstitutionPublic)
async def update_institution_status(
    institution_id: int,
    payload: InstitutionStatusUpdate,
    request: Request,
    user: User = Depends(require_permission("platform:manage")),
    db: AsyncSession = Depends(get_db),
) -> PlatformInstitutionPublic:
    try:
        return await platform_service.set_institution_status(
            db,
            institution_id=institution_id,
            status=InstitutionStatus(payload.status),
            actor=user,
            ip_address=_client_ip(request),
        )
    except platform_service.InstitutionNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
