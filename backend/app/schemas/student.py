from datetime import date

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.db.enums import StudentStatus
from app.db.models import Student
from app.domain.students import calculate_age


class StudentBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=150)
    last_name: str = Field(min_length=1, max_length=150)
    # Correo de la CUENTA del estudiante (Fase 38), no del acudiente ni del
    # contacto de emergencia — ver el comentario en `app.db.models.Student`.
    email: EmailStr | None = None
    doc_type: str | None = Field(default=None, max_length=20)
    doc_number: str | None = Field(default=None, max_length=50)
    birth_date: date
    sex: str = Field(min_length=1, max_length=1)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    medical_info: str | None = None
    allergies: str | None = None
    eps: str | None = Field(default=None, max_length=150)
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=30)

    @field_validator("birth_date")
    @classmethod
    def birth_date_not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("La fecha de nacimiento no puede ser futura.")
        return value


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=150)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    doc_type: str | None = Field(default=None, max_length=20)
    doc_number: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    medical_info: str | None = None
    allergies: str | None = None
    eps: str | None = Field(default=None, max_length=150)
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=30)


class StudentStatusUpdate(BaseModel):
    status: StudentStatus


class StudentPublic(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str | None
    has_account: bool
    doc_type: str | None
    doc_number: str | None
    birth_date: date
    age: int
    sex: str
    address: str | None
    city: str | None
    medical_info: str | None
    allergies: str | None
    eps: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    status: StudentStatus

    @classmethod
    def from_model(cls, student: Student) -> "StudentPublic":
        return cls(
            id=student.id,
            first_name=student.first_name,
            last_name=student.last_name,
            email=student.email,
            has_account=student.user_id is not None,
            doc_type=student.doc_type,
            doc_number=student.doc_number,
            birth_date=student.birth_date,
            age=calculate_age(student.birth_date),
            sex=student.sex,
            address=student.address,
            city=student.city,
            medical_info=student.medical_info,
            allergies=student.allergies,
            eps=student.eps,
            emergency_contact_name=student.emergency_contact_name,
            emergency_contact_phone=student.emergency_contact_phone,
            status=student.status,
        )


class StudentListItem(BaseModel):
    id: int
    first_name: str
    last_name: str
    doc_number: str | None
    age: int
    status: StudentStatus

    @classmethod
    def from_model(cls, student: Student) -> "StudentListItem":
        return cls(
            id=student.id,
            first_name=student.first_name,
            last_name=student.last_name,
            doc_number=student.doc_number,
            age=calculate_age(student.birth_date),
            status=student.status,
        )


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class StudentPage(BaseModel):
    items: list[StudentListItem]
    meta: PageMeta
