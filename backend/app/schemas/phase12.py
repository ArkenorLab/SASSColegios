"""Esquemas Pydantic para eventos, mensajería y galería (DTOs de entrada/salida)."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Eventos ──
class EventBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    event_date: date
    event_time: Optional[str] = Field(default=None, max_length=10)
    location: str = Field(default="", max_length=200)
    visibility: str = Field(default="parents", max_length=20)  # public | parents | courses
    status: str = Field(default="activo", max_length=30)


class EventCreate(EventBase):
    course_ids: list[int] = Field(default=[], max_length=100)


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    event_date: Optional[date] = None
    event_time: Optional[str] = Field(default=None, max_length=10)
    location: Optional[str] = Field(default=None, max_length=200)
    visibility: Optional[str] = Field(default=None, max_length=20)
    status: Optional[str] = Field(default=None, max_length=30)


class EventResponse(EventBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str


# ── Mensajería ──
class ConversationBase(BaseModel):
    subject: str = Field(default="", max_length=200)


class ConversationCreate(ConversationBase):
    participant_ids: list[int] = Field(default=[], max_length=50)


class ConversationResponse(ConversationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str


class MessageBase(BaseModel):
    content: str = Field(min_length=1)
    attachment_url: Optional[str] = Field(default=None, max_length=500)


class MessageCreate(MessageBase):
    conversation_id: int


class MessageResponse(MessageBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender_id: int
    sent_at: str
    is_read: bool


# ── Galería ──
class AlbumBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    privacy: str = Field(default="parents", max_length=20)  # public | parents | courses


class AlbumCreate(AlbumBase):
    course_ids: list[int] = Field(default=[], max_length=100)


class AlbumResponse(AlbumBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str


class MediaBase(BaseModel):
    type: str = Field(min_length=1, max_length=20)  # "photo" | "video"
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=1000)
    privacy: str = Field(default="parents", max_length=20)


class MediaCreate(MediaBase):
    file_url: str = Field(min_length=1, max_length=500)


class MediaResponse(MediaBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    album_id: int
    file_url: str
    uploaded_at: str
    uploaded_by: int