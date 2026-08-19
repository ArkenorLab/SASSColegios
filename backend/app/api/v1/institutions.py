from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.core.tokens import verify_token
from app.db.models import User
from app.db.session import get_db
from app.domain.files import detect_content_type
from app.infrastructure.storage import (
    DEFAULT_DOWNLOAD_URL_TTL_SECONDS,
    LOGO_DOWNLOAD_SALT,
    get_file_storage,
)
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
        institution_id=require_institution_id(user),
        fields=payload,
        actor=user,
        ip_address=_client_ip(request),
    )
    return await InstitutionBrandingPublic.from_model(institution)


@router.post("/me/logo", response_model=InstitutionBrandingPublic)
async def upload_own_institution_logo(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(require_permission("settings:manage")),
    db: AsyncSession = Depends(get_db),
) -> InstitutionBrandingPublic:
    """Sube un logo real (Fase 29) — mismo patrón que boletines/galería:

    contenido validado por magic bytes (nunca la extensión/`Content-Type`
    que declaró el cliente), guardado vía `FileStorage`, servido después
    solo por URL firmada de corta duración (`GET .../logo/download/
    {token}` más abajo), nunca un path público directo al archivo.
    """
    content = await file.read()
    try:
        institution = await institutions_service.upload_logo(
            db,
            institution_id=require_institution_id(user),
            content=content,
            actor=user,
            ip_address=_client_ip(request),
        )
    except institutions_service.LogoUploadError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return await InstitutionBrandingPublic.from_model(institution)


@router.get("/logo/download/{token}")
async def download_institution_logo(token: str) -> Response:
    """Pública a propósito, sin sesión/cookie — mismo patrón que

    `app.api.v1.gallery.download_media`: la autorización ya se validó al
    emitir la URL firmada (`settings:manage` del Director que la subió),
    y el logo tiene que poder mostrarse en pantallas públicas (landing,
    `/g/{slug}/login`) sin que el visitante esté autenticado.
    """
    payload = verify_token(
        token, salt=LOGO_DOWNLOAD_SALT, max_age_seconds=DEFAULT_DOWNLOAD_URL_TTL_SECONDS
    )
    if payload is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enlace de descarga inválido o vencido.")

    try:
        content = await get_file_storage().read(key=payload["key"])
    except FileNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Archivo no encontrado.") from exc

    content_type = detect_content_type(content)
    return Response(content=content, media_type=content_type)
