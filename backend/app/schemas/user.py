from pydantic import BaseModel, EmailStr, Field

from app.db.enums import UserStatus
from app.db.models import User


class StaffInviteCreate(BaseModel):
    email: EmailStr
    role_name: str = Field(min_length=1, max_length=50)


class StaffActivateAccountRequest(BaseModel):
    token: str
    password: str = Field(min_length=10)


class UserStatusUpdate(BaseModel):
    status: UserStatus


class UserPublic(BaseModel):
    id: int
    email: str
    role: str
    status: UserStatus
    must_change_password: bool

    @classmethod
    def from_model(cls, obj: User) -> "UserPublic":
        return cls(
            id=obj.id,
            email=obj.email,
            role=obj.role.name,
            status=obj.status,
            must_change_password=obj.must_change_password,
        )


class UserPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class UserPage(BaseModel):
    items: list[UserPublic]
    meta: UserPageMeta
