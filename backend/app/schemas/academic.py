"""Esquemas Pydantic para estructura académica (DTOs de entrada/salida)."""


from pydantic import BaseModel, ConfigDict, Field


# ── AcademicYear ──
class AcademicYearBase(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    is_active: bool = Field(default=False)


class AcademicYearCreate(AcademicYearBase):
    pass


class AcademicYearUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=20)
    is_active: bool | None = None


class AcademicYearResponse(AcademicYearBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: str | None = None


# ── Grade ──
class GradeBase(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    order: int = Field(default=0)
    is_active: bool = Field(default=True)


class GradeCreate(GradeBase):
    pass


class GradeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    order: int | None = None
    is_active: bool | None = None


class GradeResponse(GradeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: str | None = None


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
    grade_id: int | None = None
    academic_year_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=60)
    capacity: int | None = None
    is_active: bool | None = None


class CourseResponse(CourseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: str | None = None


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
    academic_year_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=60)
    order: int | None = None
    start_date: str | None = Field(default=None, max_length=20)
    end_date: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class AcademicPeriodResponse(AcademicPeriodBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    created_at: str
    updated_at: str
    deleted_at: str | None = None