from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.db.enums import AuditResult
from app.db.models import AuditLog, Institution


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


class InstitutionUpdate(BaseModel):
    """Solo `name`/`type` son editables desde plataforma — nunca `slug`

    (es la URL de login de la institución, ya repartida a sus
    Directores/Acudientes; cambiarla rompería enlaces guardados) ni
    `status` (eso tiene su propio endpoint dedicado, con su propia
    entrada de auditoría distinta a "se editó la institución").
    """

    name: str = Field(min_length=1, max_length=200)
    type: Literal["GUARDERIA", "COLEGIO"]


class PlatformAuditLogPublic(BaseModel):
    id: int
    institution_id: int | None
    institution_name: str | None
    user_id: int | None
    user_email: str | None
    action: str
    resource_type: str
    resource_id: int | None
    ip_address: str | None
    result: AuditResult
    extra: dict | None
    created_at: datetime

    @classmethod
    def from_model(
        cls, obj: AuditLog, *, user_email: str | None, institution_name: str | None
    ) -> "PlatformAuditLogPublic":
        return cls(
            id=obj.id,
            institution_id=obj.institution_id,
            institution_name=institution_name,
            user_id=obj.user_id,
            user_email=user_email,
            action=obj.action,
            resource_type=obj.resource_type,
            resource_id=obj.resource_id,
            ip_address=obj.ip_address,
            result=obj.result,
            extra=obj.extra,
            created_at=obj.created_at,
        )


class PlatformAuditLogPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class PlatformAuditLogPage(BaseModel):
    items: list[PlatformAuditLogPublic]
    meta: PlatformAuditLogPageMeta
