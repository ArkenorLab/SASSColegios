from datetime import datetime

from pydantic import BaseModel

from app.db.enums import AuditResult
from app.db.models import AuditLog


class AuditLogPublic(BaseModel):
    id: int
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
    def from_model(cls, obj: AuditLog, user_email: str | None) -> "AuditLogPublic":
        return cls(
            id=obj.id,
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


class AuditLogPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class AuditLogPage(BaseModel):
    items: list[AuditLogPublic]
    meta: AuditLogPageMeta
