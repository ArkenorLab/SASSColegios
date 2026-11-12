"""Esquemas Pydantic para estudiantes (DTOs de entrada/salida)."""

from datetime import date
from typing import Optional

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
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    document_type: Optional[str] = Field(default=None, min_length=1, max_length=20)
    document_number: Optional[str] = Field(default=None, min_length=1, max_length=40)
    birth_date: Optional[date] = None
    gender: Optional[str] = Field(default=None, max_length=20)
    photo_url: Optional[str] = Field(default=None, max_length=500)
    address: Optional[str] = None
    city: Optional[str] = Field(default=None, max_length=120)
    medical_info: Optional[str] = None
    allergies: Optional[str] = None
    eps: Optional[str] = Field(default=None, max_length=120)
    emergency_contact: Optional[str] = None
    extra_info: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=20)


class StudentResponse(StudentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


class StudentListResponse(BaseModel):
    items: list[StudentResponse]
    total: int
    page: int
    page_size: int
    pages: int


class StudentSearchParams(BaseModel):
    q: Optional[str] = None  # búsqueda por nombre, apellido, documento
    grade: Optional[str] = None
    course: Optional[str] = None
    status: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)