"""Endpoints de dashboard: indicadores clave para la dirección."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import DBSession, RequireStudentsRead
from app.db.models import User
from app.schemas.dashboard import DashboardResponse
from app.services.dashboard import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _get_service(db: DBSession) -> DashboardService:
    return DashboardService(db=db)


@router.get("", response_model=DashboardResponse)
async def get_dashboard(
    current_user: RequireStudentsRead,
    db: DBSession,
) -> DashboardResponse:
    """Retorna todos los indicadores del dashboard para la institución del usuario."""
    service = _get_service(db)
    data = await service.get_dashboard(current_user.institution_id)
    return DashboardResponse(**data)