"""Esquemas Pydantic para estudiantes (DTOs de entrada/salida)."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class StudentBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    document_type: str = Field(min_length=1, max_length=20)
    document_number: str = Field(min_length=1, max_length=40)
    birth_date: date
    gender: str = Field(default="", max_length=20)
    photo_url: str = Field(default="", max_length=500)
    address: str = Field(default="")
    city: str = Field(default="", max_length=120)
    medical_info: str = Field(default="")
    allergies: str = Field(default="")
    eps: str = Field(default="", max_length=120)
    emergency_contact: str = Field(default="")
    extra_info: str = Field(default="{}")
    status: str = Field(default="preinscrito", max_length=20)


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    document_type: str | None = Field(default=None, min_length=1, max_length=20)
    document_number: str | None = Field(default=None, min_length=1, max_length=40)
    birth_date: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    photo_url: str | None = Field(default=None, max_length=500)
    address: str | None = None
    city: str | None = Field(default=None, max_length=120)
    medical_info: str | None = None
    allergies: str | None = None
    eps: str | None = Field(default=None, max_length=120)
    emergency_contact: str | None = None
    extra_info: str | None = None
    status: str | None = Field(default=None, max_length=20)


class StudentResponse(StudentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: str | None = None


class StudentListResponse(BaseModel):
    items: list[StudentResponse]
    total: int
    page: int
    page_size: int
    pages: int


class StudentSearchParams(BaseModel):
    q: str | None = None  # búsqueda por nombre, apellido, documento
    grade: str | None = None
    course: str | None = None
    status: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)