from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.db.models import Institution


class PlatformInstitutionPublic(BaseModel):
    id: int
    name: str
    slug: str
    type: str
    status: str
    created_at: datetime
    director_emails: list[str]

    @classmethod
    def from_model(
        cls, institution: Institution, director_emails: list[str]
    ) -> "PlatformInstitutionPublic":
        return cls(
            id=institution.id,
            name=institution.name,
            slug=institution.slug,
            type=institution.type.value,
            status=institution.status.value,
            created_at=institution.created_at,
            director_emails=director_emails,
        )


class InstitutionStatusUpdate(BaseModel):
    status: Literal["ACTIVA", "SUSPENDIDA"]
