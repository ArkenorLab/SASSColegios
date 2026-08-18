import re
from typing import Literal

from pydantic import BaseModel, EmailStr, field_validator

from app.db.models import Institution

_HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


class InstitutionBrandingPublic(BaseModel):
    name: str
    slug: str
    logo_url: str | None
    primary_color: str | None
    accent_color: str | None

    @classmethod
    def from_model(cls, obj: Institution) -> "InstitutionBrandingPublic":
        return cls(
            name=obj.name,
            slug=obj.slug,
            logo_url=obj.logo_url,
            primary_color=obj.primary_color,
            accent_color=obj.accent_color,
        )


class InstitutionSignupRequest(BaseModel):
    institution_name: str
    slug: str
    institution_type: Literal["GUARDERIA", "COLEGIO"]
    director_email: EmailStr


class InstitutionBrandingUpdate(BaseModel):
    """Actualización parcial de marca (Fase 26) — todos los campos son

    opcionales porque el Director puede querer cambiar solo uno. No
    incluye `name`/`slug`/`type`: cambiar el slug rompería enlaces ya
    compartidos a `/g/{slug}/login`, fuera de alcance de esta fase.
    """

    logo_url: str | None = None
    primary_color: str | None = None
    accent_color: str | None = None

    @field_validator("logo_url")
    @classmethod
    def _validate_logo_url(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith(("http://", "https://")):
            raise ValueError("logo_url debe empezar con http:// o https://")
        return value

    @field_validator("primary_color", "accent_color")
    @classmethod
    def _validate_hex_color(cls, value: str | None) -> str | None:
        if value is not None and not _HEX_COLOR_PATTERN.match(value):
            raise ValueError("El color debe ser un hex de 6 dígitos, ej. #148B83.")
        return value
