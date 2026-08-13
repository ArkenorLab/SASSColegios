from pydantic import BaseModel, EmailStr, Field

from app.db.enums import GuardianRelationshipType
from app.db.models import Guardian, StudentGuardian


class GuardianBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=150)
    last_name: str = Field(min_length=1, max_length=150)
    doc_type: str = Field(min_length=1, max_length=20)
    doc_number: str = Field(min_length=1, max_length=50)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=255)


class GuardianCreate(GuardianBase):
    pass


class GuardianUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=150)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=255)


class GuardianPublic(BaseModel):
    id: int
    first_name: str
    last_name: str
    doc_type: str
    doc_number: str
    phone: str | None
    email: str | None
    address: str | None
    has_account: bool

    @classmethod
    def from_model(cls, guardian: Guardian) -> "GuardianPublic":
        return cls(
            id=guardian.id,
            first_name=guardian.first_name,
            last_name=guardian.last_name,
            doc_type=guardian.doc_type,
            doc_number=guardian.doc_number,
            phone=guardian.phone,
            email=guardian.email,
            address=guardian.address,
            has_account=guardian.user_id is not None,
        )


class GuardianPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class GuardianPage(BaseModel):
    items: list[GuardianPublic]
    meta: GuardianPageMeta


class StudentGuardianLinkCreate(BaseModel):
    guardian_id: int
    relationship_type: GuardianRelationshipType
    is_primary_contact: bool = False
    financial_responsible: bool = False
    can_pickup: bool = True


class StudentGuardianLinkUpdate(BaseModel):
    relationship_type: GuardianRelationshipType | None = None
    is_primary_contact: bool | None = None
    financial_responsible: bool | None = None
    can_pickup: bool | None = None


class StudentGuardianPublic(BaseModel):
    guardian: GuardianPublic
    relationship_type: GuardianRelationshipType
    is_primary_contact: bool
    financial_responsible: bool
    can_pickup: bool

    @classmethod
    def from_model(cls, link: StudentGuardian) -> "StudentGuardianPublic":
        return cls(
            guardian=GuardianPublic.from_model(link.guardian),
            relationship_type=link.relationship_type,
            is_primary_contact=link.is_primary_contact,
            financial_responsible=link.financial_responsible,
            can_pickup=link.can_pickup,
        )


class CreateAccountResponse(BaseModel):
    message: str


class ActivateAccountRequest(BaseModel):
    token: str
    password: str = Field(min_length=10)
