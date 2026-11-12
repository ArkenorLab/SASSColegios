"""Esquemas Pydantic para matrículas y documentos (DTOs de entrada/salida)."""

from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── DocumentType ──
class DocumentTypeBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    is_required: bool = Field(default=True)


class DocumentTypeCreate(DocumentTypeBase):
    pass


class DocumentTypeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    is_required: Optional[bool] = None


class DocumentTypeResponse(DocumentTypeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── Enrollment ──
class EnrollmentBase(BaseModel):
    student_id: int
    course_id: int
    academic_year_id: int
    enrollment_date: date
    status: str = Field(default="pendiente", max_length=30)
    contract_info: str = Field(default="{}")
    financial_status: str = Field(default="al_dia", max_length=30)
    withdrawal_reason: str = Field(default="")


class EnrollmentCreate(EnrollmentBase):
    pass


class EnrollmentUpdate(BaseModel):
    student_id: Optional[int] = None
    course_id: Optional[int] = None
    academic_year_id: Optional[int] = None
    enrollment_date: Optional[date] = None
    status: Optional[str] = Field(default=None, max_length=30)
    contract_info: Optional[str] = None
    financial_status: Optional[str] = Field(default=None, max_length=30)
    withdrawal_reason: Optional[str] = None


class EnrollmentResponse(EnrollmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── EnrollmentDocument ──
class EnrollmentDocumentBase(BaseModel):
    document_type_id: int
    file_url: str = Field(min_length=1, max_length=500)
    file_name: str = Field(default="", max_length=255)
    mime_type: str = Field(default="", max_length=100)
    size_bytes: int = Field(default=0)


class EnrollmentDocumentCreate(EnrollmentDocumentBase):
    pass


class EnrollmentDocumentResponse(EnrollmentDocumentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    enrollment_id: int
    created_at: str
    updated_at: str