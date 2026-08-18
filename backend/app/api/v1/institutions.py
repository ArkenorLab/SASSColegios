from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_permission
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import MessageResponse
from app.schemas.institution import (
    InstitutionBrandingPublic,
    InstitutionBrandingUpdate,
    InstitutionSignupRequest,
)
from app.services import institutions as institutions_service

router = APIRouter(prefix="/institutions", tags=["institutions"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/signup", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def signup_institution(
    payload: InstitutionSignupRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    try:
        await institutions_service.request_institution_signup(
            db,
            institution_name=payload.institution_name,
            slug=payload.slug,
            institution_type=payload.institution_type,
            director_email=payload.director_email,
            ip_address=_client_ip(request),
        )
    except institutions_service.SlugInvalidError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except (
        institutions_service.SlugTakenError,
        institutions_service.DirectorEmailTakenError,
    ) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return MessageResponse(
        message="Institución creada. Revisa el correo del Director para activar la cuenta."
    )


@router.get("/by-slug/{slug}", response_model=InstitutionBrandingPublic)
async def get_institution_branding(
    slug: str, db: AsyncSession = Depends(get_db)
) -> InstitutionBrandingPublic:
    branding = await institutions_service.get_branding_by_slug(db, slug)
    if branding is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Institución no encontrada.")
    return branding


@router.patch("/me", response_model=InstitutionBrandingPublic)
async def update_own_institution_branding(
    payload: InstitutionBrandingUpdate,
    request: Request,
    user: User = Depends(require_permission("settings:manage")),
    db: AsyncSession = Depends(get_db),
) -> InstitutionBrandingPublic:
    """Usa siempre `user.institution_id` del actor autenticado, nunca un ID

    de la URL — así ninguna institución puede editar la de otra por
    construcción (ver Fase 25, auditoría de aislamiento multi-tenant).
    """
    institution = await institutions_service.update_branding(
        db,
        institution_id=user.institution_id,
        fields=payload,
        actor=user,
        ip_address=_client_ip(request),
    )
    return InstitutionBrandingPublic.from_model(institution)
