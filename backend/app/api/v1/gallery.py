"""Endpoints de galería: álbumes y multimedia."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.schemas.phase12 import (
    AlbumCreate,
    AlbumResponse,
    MediaCreate,
    MediaResponse,
)
from app.services.phase12 import GalleryService

router = APIRouter(prefix="/albums", tags=["gallery"])


def _get_service(db: DBSession) -> GalleryService:
    return GalleryService(db=db)


@router.post("", response_model=AlbumResponse, status_code=status.HTTP_201_CREATED)
async def create_album(
    data: AlbumCreate,
    current_user: User = Depends(require_permission("gallery:write")),
    db: DBSession = Depends(),
) -> AlbumResponse:
    service = _get_service(db)
    album = await service.create_album(data, current_user.institution_id, current_user.id)
    return AlbumResponse.model_validate(album)


@router.get("", response_model=list[AlbumResponse])
async def list_albums(
    current_user: User = Depends(require_permission("gallery:read")),
    db: DBSession = Depends(),
) -> list[AlbumResponse]:
    service = _get_service(db)
    albums = await service.list_albums(current_user.institution_id)
    return [AlbumResponse.model_validate(a) for a in albums]


@router.post("/{album_id}/media", response_model=MediaResponse, status_code=status.HTTP_201_CREATED)
async def add_media(
    album_id: int,
    data: MediaCreate,
    current_user: User = Depends(require_permission("gallery:write")),
    db: DBSession = Depends(),
) -> MediaResponse:
    service = _get_service(db)
    media = await service.add_media(data, album_id, current_user.id)
    return MediaResponse.model_validate(media)


@router.get("/{album_id}/media", response_model=list[MediaResponse])
async def list_media(
    album_id: int,
    current_user: User = Depends(require_permission("gallery:read")),
    db: DBSession = Depends(),
) -> list[MediaResponse]:
    service = _get_service(db)
    media = await service.list_media(album_id)
    return [MediaResponse.model_validate(m) for m in media]