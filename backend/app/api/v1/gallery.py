import math

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.core.tokens import verify_token
from app.db.enums import MediaType
from app.db.models import Album, User
from app.db.session import get_db
from app.domain.files import InvalidFileError, detect_content_type, validate_photo_file
from app.infrastructure.storage import (
    DEFAULT_DOWNLOAD_URL_TTL_SECONDS,
    MEDIA_DOWNLOAD_SALT,
    get_file_storage,
)
from app.repositories import gallery as gallery_repo
from app.schemas.gallery import (
    AlbumCreate,
    AlbumPage,
    AlbumPageMeta,
    AlbumPublic,
    MediaDownloadResponse,
    MediaPage,
    MediaPageMeta,
    MediaPublic,
)
from app.services import gallery as gallery_service
from app.services.authorization import user_can_view_album

router = APIRouter(tags=["gallery"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/albums", response_model=AlbumPublic, status_code=status.HTTP_201_CREATED)
async def create_album(
    payload: AlbumCreate,
    request: Request,
    user: User = Depends(require_permission("gallery:write")),
    db: AsyncSession = Depends(get_db),
) -> AlbumPublic:
    album = await gallery_service.create_album(
        db,
        institution_id=require_institution_id(user),
        actor=user,
        ip_address=_client_ip(request),
        fields=payload.model_dump(),
    )
    return AlbumPublic.from_model(album)


@router.get("/albums", response_model=AlbumPage)
async def list_albums(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("gallery:read")),
    db: AsyncSession = Depends(get_db),
) -> AlbumPage:
    albums, total = await gallery_service.list_visible_albums(
        db, user=user, page=page, page_size=page_size
    )
    pages = math.ceil(total / page_size) if total else 0
    return AlbumPage(
        items=[AlbumPublic.from_model(a) for a in albums],
        meta=AlbumPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


async def _get_album_or_404(db: AsyncSession, user: User, album_id: int) -> Album:
    album = await gallery_repo.get_by_id(db, require_institution_id(user), album_id)
    if album is None or not await user_can_view_album(db, user, album):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Álbum no encontrado.")
    return album


@router.get("/albums/{album_id}", response_model=AlbumPublic)
async def get_album(
    album_id: int,
    user: User = Depends(require_permission("gallery:read")),
    db: AsyncSession = Depends(get_db),
) -> AlbumPublic:
    album = await _get_album_or_404(db, user, album_id)
    return AlbumPublic.from_model(album)


@router.get("/albums/{album_id}/media", response_model=MediaPage)
async def list_media(
    album_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    user: User = Depends(require_permission("gallery:read")),
    db: AsyncSession = Depends(get_db),
) -> MediaPage:
    await _get_album_or_404(db, user, album_id)
    media, total = await gallery_repo.list_media(db, album_id, page=page, page_size=page_size)
    pages = math.ceil(total / page_size) if total else 0
    return MediaPage(
        items=[MediaPublic.from_model(m) for m in media],
        meta=MediaPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.post(
    "/albums/{album_id}/media", response_model=MediaPublic, status_code=status.HTTP_201_CREATED
)
async def upload_media(
    album_id: int,
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(require_permission("gallery:write")),
    db: AsyncSession = Depends(get_db),
) -> MediaPublic:
    album = await _get_album_or_404(db, user, album_id)

    content = await file.read()
    try:
        validate_photo_file(content)
    except InvalidFileError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    # El video queda fuera de esta fase (Fase 12, galería "básica") — ver
    # CHANGELOG.md. `validate_photo_file` ya rechaza cualquier cosa que no
    # sea JPG/PNG, así que el tipo siempre es FOTO acá.
    media = await gallery_service.upload_media(
        db,
        album=album,
        content=content,
        media_type=MediaType.FOTO,
        actor=user,
        ip_address=_client_ip(request),
    )
    return MediaPublic.from_model(media)


@router.get(
    "/albums/{album_id}/media/{media_id}/download-url", response_model=MediaDownloadResponse
)
async def get_media_download_url(
    album_id: int,
    media_id: int,
    user: User = Depends(require_permission("gallery:read")),
    db: AsyncSession = Depends(get_db),
) -> MediaDownloadResponse:
    await _get_album_or_404(db, user, album_id)

    media = await gallery_repo.get_media(db, album_id, media_id)
    if media is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Archivo no encontrado.")

    url = await get_file_storage().generate_download_url(
        key=media.file_url,
        download_path="/api/v1/media/download",
        salt=MEDIA_DOWNLOAD_SALT,
    )
    return MediaDownloadResponse(url=url, expires_in=DEFAULT_DOWNLOAD_URL_TTL_SECONDS)


@router.get("/media/download/{token}")
async def download_media(token: str) -> Response:
    """Descarga real vía URL firmada — mismo patrón que los boletines

    (`app.api.v1.reports.download_report`): sin sesión/cookie a propósito,
    la autorización ya se validó al emitir la URL.
    """
    payload = verify_token(
        token, salt=MEDIA_DOWNLOAD_SALT, max_age_seconds=DEFAULT_DOWNLOAD_URL_TTL_SECONDS
    )
    if payload is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enlace de descarga inválido o vencido.")

    try:
        content = await get_file_storage().read(key=payload["key"])
    except FileNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Archivo no encontrado.") from exc

    content_type = detect_content_type(content)
    return Response(content=content, media_type=content_type)
