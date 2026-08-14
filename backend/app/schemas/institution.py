from typing import Literal

from pydantic import BaseModel, EmailStr

from app.db.models import Institution


class InstitutionBrandingPublic(BaseModel):
    name: str
    slug: str
    logo_url: str | None
    primary_color: str | None

    @classmethod
    def from_model(cls, obj: Institution) -> "InstitutionBrandingPublic":
        return cls(
            name=obj.name,
            slug=obj.slug,
            logo_url=obj.logo_url,
            primary_color=obj.primary_color,
        )


class InstitutionSignupRequest(BaseModel):
    institution_name: str
    slug: str
    institution_type: Literal["GUARDERIA", "COLEGIO"]
    director_email: EmailStr
