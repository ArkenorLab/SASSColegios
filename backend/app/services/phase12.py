"""Servicios de eventos, mensajería y galería (Fase 12)."""

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Album,
    Conversation,
    ConversationParticipant,
    Course,
    Event,
    Media,
    Message,
)
from app.schemas.phase12 import (
    AlbumCreate,
    ConversationCreate,
    EventCreate,
    EventUpdate,
    MediaCreate,
    MessageCreate,
)


class EventService:
    """Lógica de negocio de eventos y calendario."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(self, data: EventCreate, institution_id: int, created_by: int) -> Event:
        event = Event(
            institution_id=institution_id,
            title=data.title,
            description=data.description,
            event_date=data.event_date,
            event_time=data.event_time or "",
            location=data.location,
            visibility=data.visibility,
            status=data.status,
        )
        self._db.add(event)
        await self._db.commit()
        await self._db.refresh(event)

        # Vincular cursos
        for course_id in data.course_ids:
            self._db.add(EventCourseLink(event_id=event.id, course_id=course_id))
        await self._db.commit()
        return event

    async def list(
        self, institution_id: int, course_id: int | None = None
    ) -> list[Event]:
        query = select(Event).where(
            Event.institution_id == institution_id,
        )
        if course_id:
            query = query.join(EventCourseLink).where(
                EventCourseLink.course_id == course_id
            )
        result = await self._db.execute(query)
        return result.scalars().all()

    async def get(self, event_id: int, institution_id: int) -> Event | None:
        result = await self._db.execute(
            select(Event).where(
                Event.id == event_id,
                Event.institution_id == institution_id,
            )
        )
        return result.scalar_one_or_none()

    async def update(
        self, event_id: int, institution_id: int, data: EventUpdate
    ) -> Event | None:
        event = await self.get(event_id, institution_id)
        if event is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(event, field, value)
        await self._db.commit()
        await self._db.refresh(event)
        return event


class MessagingService:
    """Lógica de negocio de conversaciones y mensajes."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create_conversation(
        self, data: ConversationCreate, institution_id: int, created_by: int
    ) -> Conversation:
        conv = Conversation(
            institution_id=institution_id,
            subject=data.subject,
        )
        self._db.add(conv)
        await self._db.commit()
        await self._db.refresh(conv)

        # Agregar participantes
        for user_id in data.participant_ids:
            self._db.add(
                ConversationParticipant(
                    conversation_id=conv.id,
                    user_id=user_id,
                )
            )
        await self._db.commit()
        return conv

    async def list_conversations(
        self, institution_id: int, user_id: int
    ) -> list[Conversation]:
        result = await self._db.execute(
            select(Conversation)
            .join(ConversationParticipant)
            .where(
                Conversation.institution_id == institution_id,
                ConversationParticipant.user_id == user_id,
            )
        )
        return result.scalars().all()

    async def send_message(
        self, data: MessageCreate, sender_id: int
    ) -> Message:
        msg = Message(
            conversation_id=data.conversation_id,
            sender_id=sender_id,
            content=data.content,
            attachment_url=data.attachment_url or "",
        )
        self._db.add(msg)
        await self._db.commit()
        await self._db.refresh(msg)
        return msg

    async def list_messages(
        self, conversation_id: int
    ) -> list[Message]:
        result = await self._db.execute(
            select(Message).where(
                Message.conversation_id == conversation_id,
            ).order_by(Message.sent_at)
        )
        return result.scalars().all()


class GalleryService:
    """Lógica de negocio de álbumes y multimedia."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create_album(
        self, data: AlbumCreate, institution_id: int, created_by: int
    ) -> Album:
        album = Album(
            institution_id=institution_id,
            title=data.title,
            description=data.description,
            privacy=data.privacy,
        )
        self._db.add(album)
        await self._db.commit()
        await self._db.refresh(album)

        for course_id in data.course_ids:
            self._db.add(AlbumCourseLink(album_id=album.id, course_id=course_id))
        await self._db.commit()
        return album

    async def list_albums(self, institution_id: int) -> list[Album]:
        result = await self._db.execute(
            select(Album).where(Album.institution_id == institution_id)
        )
        return result.scalars().all()

    async def add_media(
        self, data: MediaCreate, album_id: int, uploaded_by: int
    ) -> Media:
        media = Media(
            album_id=album_id,
            type=data.type,
            file_url=data.file_url,
            title=data.title,
            description=data.description,
            privacy=data.privacy,
            uploaded_by=uploaded_by,
        )
        self._db.add(media)
        await self._db.commit()
        await self._db.refresh(media)
        return media

    async def list_media(self, album_id: int) -> list[Media]:
        result = await self._db.execute(
            select(Media).where(Media.album_id == album_id)
        )
        return result.scalars().all()


# Tablas de asociación (definidas inline para evitar importaciones circulares)
from sqlalchemy import Column, ForeignKey, Integer, Table

EventCourseLink = Table(
    "event_courses",
    Column("event_id", Integer, ForeignKey("events.id"), primary_key=True),
    Column("course_id", Integer, ForeignKey("courses.id"), primary_key=True),
)

AlbumCourseLink = Table(
    "album_courses",
    Column("album_id", Integer, ForeignKey("albums.id"), primary_key=True),
    Column("course_id", Integer, ForeignKey("courses.id"), primary_key=True),
)