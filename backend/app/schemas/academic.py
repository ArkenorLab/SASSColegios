"""Esquemas Pydantic para estructura académica (DTOs de entrada/salida)."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── AcademicYear ──
class AcademicYearBase(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    is_active: bool = Field(default=False)


class AcademicYearCreate(AcademicYearBase):
    pass


class AcademicYearUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=20)
    is_active: Optional[bool] = None


class AcademicYearResponse(AcademicYearBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── Grade ──
class GradeBase(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    order: int = Field(default=0)
    is_active: bool = Field(default=True)


class GradeCreate(GradeBase):
    pass


class GradeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=60)
    order: Optional[int] = None
    is_active: Optional[bool] = None


class GradeResponse(GradeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── Course ──
class CourseBase(BaseModel):
    grade_id: int
    academic_year_id: int
    name: str = Field(min_length=1, max_length=60)
    capacity: int = Field(default=0)
    is_active: bool = Field(default=True)


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    grade_id: Optional[int] = None
    academic_year_id: Optional[int] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=60)
    capacity: Optional[int] = None
    is_active: Optional[bool] = None


class CourseResponse(CourseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None


# ── AcademicPeriod ──
class AcademicPeriodBase(BaseModel):
    academic_year_id: int
    name: str = Field(min_length=1, max_length=60)
    order: int
    start_date: str = Field(default="", max_length=20)
    end_date: str = Field(default="", max_length=20)
    is_active: bool = Field(default=False)


class AcademicPeriodCreate(AcademicPeriodBase):
    pass


class AcademicPeriodUpdate(BaseModel):
    academic_year_id: Optional[int] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=60)
    order: Optional[int] = None
    start_date: Optional[str] = Field(default=None, max_length=20)
    end_date: Optional[str] = Field(default=None, max_length=20)
    is_active: Optional[bool] = None


class AcademicPeriodResponse(AcademicPeriodBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: Optional[str] = None