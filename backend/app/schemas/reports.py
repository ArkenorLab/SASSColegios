"""Esquemas Pydantic para boletines y storage (DTOs de entrada/salida)."""

from pydantic import BaseModel, ConfigDict, Field


class ReportGradeBase(BaseModel):
    subject_name: str = Field(min_length=1, max_length=100)
    grade: float = Field(ge=0, le=10)
    observation: str = Field(default="", max_length=500)


class ReportGradeCreate(ReportGradeBase):
    pass


class ReportGradeResponse(ReportGradeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int


class ReportBase(BaseModel):
    student_id: int
    academic_period_id: int
    file_name: str = Field(min_length=1, max_length=255)
    version: int = Field(default=1, ge=1)


class ReportCreate(ReportBase):
    grades: list[ReportGradeCreate] = Field(default_factory=list)


class ReportUpdate(BaseModel):
    student_id: int | None = None
    academic_period_id: int | None = None
    file_name: str | None = Field(default=None, min_length=1, max_length=255)
    version: int | None = Field(default=None, ge=1)


class ReportResponse(ReportBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    file_url: str
    file_name: str
    version: int
    uploaded_by: int
    replaced_by: int | None = None
    final_average: float | None = None
    created_at: str
    updated_at: str
    deleted_at: str | None = None
    grades: list[ReportGradeResponse] = []


class ReportListResponse(BaseModel):
    items: list[ReportResponse]
    total: int
    page: int
    page_size: int
    pages: int


class SignedUrlResponse(BaseModel):
    url: str
    expires_in: int