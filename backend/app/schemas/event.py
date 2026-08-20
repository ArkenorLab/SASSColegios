from datetime import date, time

from pydantic import BaseModel, Field, model_validator

from app.db.enums import EventStatus, EventVisibility
from app.db.models import Event


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    event_date: date
    start_time: time | None = None
    end_time: time | None = None
    location: str | None = Field(default=None, max_length=255)
    visibility: EventVisibility = EventVisibility.SOLO_PADRES
    course_ids: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def _course_ids_only_for_scoped_visibility(self) -> "EventCreate":
        if self.visibility == EventVisibility.CURSOS_ESPECIFICOS and not self.course_ids:
            raise ValueError(
                "Un evento con visibilidad CURSOS_ESPECIFICOS necesita al menos un curso."
            )
        if self.visibility != EventVisibility.CURSOS_ESPECIFICOS and self.course_ids:
            raise ValueError("course_ids solo aplica cuando visibility es CURSOS_ESPECIFICOS.")
        return self


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    event_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    location: str | None = Field(default=None, max_length=255)


class EventStatusUpdate(BaseModel):
    status: EventStatus


class EventPublic(BaseModel):
    id: int
    title: str
    description: str | None
    event_date: date
    start_time: time | None
    end_time: time | None
    location: str | None
    visibility: EventVisibility
    status: EventStatus
    course_ids: list[int]

    @classmethod
    def from_model(cls, obj: Event) -> "EventPublic":
        return cls(
            id=obj.id,
            title=obj.title,
            description=obj.description,
            event_date=obj.event_date,
            start_time=obj.start_time,
            end_time=obj.end_time,
            location=obj.location,
            visibility=obj.visibility,
            status=obj.status,
            course_ids=[c.course_id for c in obj.courses],
        )


class EventPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class EventPage(BaseModel):
    items: list[EventPublic]
    meta: EventPageMeta
