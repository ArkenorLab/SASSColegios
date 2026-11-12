"""Esquemas Pydantic para boletines y storage (DTOs de entrada/salida)."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ReportBase(BaseModel):
    student_id: int
    academic_period_id: int
    file_name: str = Field(min_length=1, max_length=255)
    version: int = Field(default=1, ge=1)


class ReportCreate(ReportBase):
    pass


class ReportUpdate(BaseModel):
    student_id: Optional[int] = None
    academic_period_id: Optional[int] = None
    file_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    version: Optional[int] = Field(default=None, ge=1)


class ReportResponse(ReportBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    file_url: str
    uploaded_by: int
    replaced_by: Optional[int] = None
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


class ReportListResponse(BaseModel):
    items: list[ReportResponse]
    total: int
    page: int
    page_size: int
    pages: int


class SignedUrlResponse(BaseModel):
    url: str
    expires_in: int