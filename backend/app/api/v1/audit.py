import math

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import audit as audit_repo
from app.schemas.audit import AuditLogPage, AuditLogPageMeta, AuditLogPublic

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=AuditLogPage)
async def list_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: User = Depends(require_permission("audit:read")),
    db: AsyncSession = Depends(get_db),
) -> AuditLogPage:
    rows, total = await audit_repo.search(
        db,
        require_institution_id(user),
        action=action,
        resource_type=resource_type,
        page=page,
        page_size=page_size,
    )
    pages = math.ceil(total / page_size) if total else 0
    return AuditLogPage(
        items=[AuditLogPublic.from_model(log, email) for log, email in rows],
        meta=AuditLogPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )
