"""Esquemas Pydantic para padres/acudientes (DTOs de entrada/salida)."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class GuardianBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    document_type: str = Field(default="", max_length=20)
    document_number: str = Field(default="", max_length=40)
    phone: str = Field(default="", max_length=30)
    email: Optional[EmailStr] = None
    is_financial_responsible: bool = Field(default=False)


class GuardianCreate(GuardianBase):
    pass


class GuardianUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    document_type: Optional[str] = Field(default=None, max_length=20)
    document_number: Optional[str] = Field(default=None, max_length=40)
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[EmailStr] = None
    is_financial_responsible: Optional[bool] = None


class GuardianResponse(GuardianBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    user_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


class GuardianListResponse(BaseModel):
    items: list[GuardianResponse]
    total: int
    page: int
    page_size: int
    pages: int


class GuardianSearchParams(BaseModel):
    q: Optional[str] = None  # búsqueda por nombre, apellido, documento, email
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class StudentGuardianLink(BaseModel):
    student_id: int
    relationship_type: str = Field(default="otro", max_length=20)
    is_primary_contact: bool = Field(default=False)
    financial_responsible: bool = Field(default=False)