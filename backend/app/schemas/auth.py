"""Esquemas Pydantic para autenticación (DTOs de entrada/salida)."""

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginResponse(BaseModel):
    session_token: str
    user_id: int
    email: str
    role: str
    institution_id: int
    must_change_password: bool


class ActivateRequest(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)


class ActivateResponse(BaseModel):
    message: str


class LogoutResponse(BaseModel):
    message: str


class MeResponse(BaseModel):
    user_id: int
    email: str
    first_name: str
    last_name: str
    role: str
    institution_id: int
    is_active: bool
    must_change_password: bool


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)