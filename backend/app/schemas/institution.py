import re
from typing import Literal

from pydantic import BaseModel, EmailStr, field_validator

from app.db.models import Institution
from app.infrastructure.storage import LOGO_DOWNLOAD_SALT, get_file_storage

_HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")

# Catálogo cerrado de fuentes (Fase 35) — el frontend las empaqueta de
# antemano con `next/font/google` (sin red en runtime), así que solo estas
# claves tienen una fuente real para mostrar. Nunca texto libre: ver el
# comentario en `app.db.models.Institution.font_family`.
FONT_CHOICES = ("inter", "poppins", "nunito", "lora", "roboto", "merriweather", "montserrat")


class InstitutionBrandingPublic(BaseModel):
    name: str
    slug: str
    logo_url: str | None
    primary_color: str | None
    accent_color: str | None
    font_family: str | None

    @classmethod
    async def from_model(cls, obj: Institution) -> "InstitutionBrandingPublic":
        logo_url = obj.logo_url
        if obj.logo_storage_key:
            # Un logo subido de verdad (Fase 29) le gana al `logo_url`
            # pegado a mano — la URL se genera de nuevo en cada respuesta
            # (nunca se guarda), mismo patrón de URL firmada de corta
            # duración que boletines/galería, nunca un path público
            # directo al archivo (ver SECURITY.md).
            logo_url = await get_file_storage().generate_download_url(
                key=obj.logo_storage_key,
                download_path="/api/v1/institutions/logo/download",
                salt=LOGO_DOWNLOAD_SALT,
            )
        return cls(
            name=obj.name,
            slug=obj.slug,
            logo_url=logo_url,
            primary_color=obj.primary_color,
            accent_color=obj.accent_color,
            font_family=obj.font_family,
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
    font_family: str | None = None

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

    @field_validator("font_family")
    @classmethod
    def _validate_font_family(cls, value: str | None) -> str | None:
        if value is not None and value not in FONT_CHOICES:
            raise ValueError(f"Fuente inválida. Opciones: {', '.join(FONT_CHOICES)}.")
        return value
