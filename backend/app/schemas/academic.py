from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.db.enums import DocumentRequirement
from app.db.models import AcademicPeriod, AcademicYear, Course, DocumentType, Grade


class AcademicYearCreate(BaseModel):
    year: int = Field(ge=2000, le=9999)
    start_date: date
    end_date: date
    is_current: bool = False

    @model_validator(mode="after")
    def end_after_start(self) -> "AcademicYearCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date debe ser posterior a start_date.")
        return self


class AcademicYearPublic(BaseModel):
    id: int
    year: int
    start_date: date
    end_date: date
    is_current: bool

    @classmethod
    def from_model(cls, obj: AcademicYear) -> "AcademicYearPublic":
        return cls(
            id=obj.id,
            year=obj.year,
            start_date=obj.start_date,
            end_date=obj.end_date,
            is_current=obj.is_current,
        )


class AcademicPeriodCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    order: int = Field(ge=1)
    start_date: date
    end_date: date


class AcademicPeriodPublic(BaseModel):
    id: int
    name: str
    order: int
    start_date: date
    end_date: date

    @classmethod
    def from_model(cls, obj: AcademicPeriod) -> "AcademicPeriodPublic":
        return cls(
            id=obj.id,
            name=obj.name,
            order=obj.order,
            start_date=obj.start_date,
            end_date=obj.end_date,
        )


class GradeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    order: int = Field(ge=1)


class GradeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    order: int | None = Field(default=None, ge=1)
    active: bool | None = None


class GradePublic(BaseModel):
    id: int
    name: str
    order: int
    active: bool

    @classmethod
    def from_model(cls, obj: Grade) -> "GradePublic":
        return cls(id=obj.id, name=obj.name, order=obj.order, active=obj.active)


class CourseCreate(BaseModel):
    grade_id: int
    academic_year_id: int
    name: str = Field(min_length=1, max_length=100)
    capacity: int | None = Field(default=None, ge=1)


class CourseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    capacity: int | None = Field(default=None, ge=1)
    active: bool | None = None


class CoursePublic(BaseModel):
    id: int
    grade_id: int
    academic_year_id: int
    name: str
    capacity: int | None
    active: bool

    @classmethod
    def from_model(cls, obj: Course) -> "CoursePublic":
        return cls(
            id=obj.id,
            grade_id=obj.grade_id,
            academic_year_id=obj.academic_year_id,
            name=obj.name,
            capacity=obj.capacity,
            active=obj.active,
        )


class DocumentTypeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    requirement: DocumentRequirement = DocumentRequirement.OBLIGATORIO


class DocumentTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    requirement: DocumentRequirement | None = None
    active: bool | None = None


class DocumentTypePublic(BaseModel):
    id: int
    name: str
    requirement: DocumentRequirement
    active: bool

    @classmethod
    def from_model(cls, obj: DocumentType) -> "DocumentTypePublic":
        return cls(id=obj.id, name=obj.name, requirement=obj.requirement, active=obj.active)
