"""Esquemas Pydantic para padres/acudientes (DTOs de entrada/salida)."""


from pydantic import BaseModel, ConfigDict, EmailStr, Field


class GuardianBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    document_type: str = Field(default="", max_length=20)
    document_number: str = Field(default="", max_length=40)
    phone: str = Field(default="", max_length=30)
    email: EmailStr | None = None
    is_financial_responsible: bool = Field(default=False)


class GuardianCreate(GuardianBase):
    pass


class GuardianUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    document_type: str | None = Field(default=None, max_length=20)
    document_number: str | None = Field(default=None, max_length=40)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    is_financial_responsible: bool | None = None


class GuardianResponse(GuardianBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    institution_id: int
    user_id: int
    created_at: str
    updated_at: str
    deleted_at: str | None = None


class GuardianListResponse(BaseModel):
    items: list[GuardianResponse]
    total: int
    page: int
    page_size: int
    pages: int


class GuardianSearchParams(BaseModel):
    q: str | None = None  # búsqueda por nombre, apellido, documento, email
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class StudentGuardianLink(BaseModel):
    student_id: int
    relationship_type: str = Field(default="otro", max_length=20)
    is_primary_contact: bool = Field(default=False)
    financial_responsible: bool = Field(default=False)