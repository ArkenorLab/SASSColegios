from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.db.enums import AlbumPrivacy, MediaType
from app.db.models import Album, Media


class AlbumCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    privacy: AlbumPrivacy = AlbumPrivacy.SOLO_PADRES
    course_ids: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def _course_ids_only_for_scoped_privacy(self) -> "AlbumCreate":
        if self.privacy == AlbumPrivacy.CURSOS_ESPECIFICOS and not self.course_ids:
            raise ValueError(
                "Un álbum con privacidad CURSOS_ESPECIFICOS necesita al menos un curso."
            )
        if self.privacy != AlbumPrivacy.CURSOS_ESPECIFICOS and self.course_ids:
            raise ValueError("course_ids solo aplica cuando privacy es CURSOS_ESPECIFICOS.")
        return self


class AlbumPublic(BaseModel):
    id: int
    name: str
    privacy: AlbumPrivacy
    course_ids: list[int]

    @classmethod
    def from_model(cls, obj: Album) -> "AlbumPublic":
        return cls(
            id=obj.id,
            name=obj.name,
            privacy=obj.privacy,
            course_ids=[c.course_id for c in obj.courses],
        )


class MediaPublic(BaseModel):
    id: int
    album_id: int
    media_type: MediaType
    uploaded_at: datetime

    @classmethod
    def from_model(cls, obj: Media) -> "MediaPublic":
        return cls(
            id=obj.id, album_id=obj.album_id, media_type=obj.media_type, uploaded_at=obj.uploaded_at
        )


class MediaDownloadResponse(BaseModel):
    url: str
    expires_in: int


class AlbumPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class AlbumPage(BaseModel):
    items: list[AlbumPublic]
    meta: AlbumPageMeta


class MediaPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class MediaPage(BaseModel):
    items: list[MediaPublic]
    meta: MediaPageMeta
