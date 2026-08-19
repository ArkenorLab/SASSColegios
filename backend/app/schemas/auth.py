from pydantic import BaseModel, EmailStr, Field

from app.schemas.institution import InstitutionBrandingPublic


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    remember_me: bool = False


class UserPublic(BaseModel):
    id: int
    email: EmailStr
    role: str
    must_change_password: bool
    # `None` solo para un Super Admin de plataforma (Fase 33) — nunca para
    # una cuenta de institución (Director/Docente/Padre/Estudiante).
    institution: InstitutionBrandingPublic | None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=10)


class MessageResponse(BaseModel):
    message: str
