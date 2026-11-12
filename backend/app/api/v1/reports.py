"""Endpoints de boletines: subir, listar, descargar (URL firmada), reemplazar."""

from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, status, UploadFile

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.infrastructure.storage import StorageService
from app.schemas.reports import (
    ReportCreate,
    ReportListResponse,
    ReportResponse,
    ReportUpdate,
    SignedUrlResponse,
)
from app.services.reports import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])


def _get_service(db: DBSession) -> ReportService:
    return ReportService(db=db, storage=StorageService())


@router.post("", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
async def upload_report(
    student_id: int,
    academic_period_id: int,
    file_name: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("reports:write")),
    db: DBSession = Depends(),
) -> ReportResponse:
    """Sube un boletín (archivo) para un estudiante."""
    file_data = await file.read()
    service = _get_service(db)
    data = ReportCreate(
        student_id=student_id,
        academic_period_id=academic_period_id,
        file_name=file_name,
    )
    report = await service.upload(
        data=data,
        institution_id=current_user.institution_id,
        uploaded_by=current_user.id,
        file_data=file_data,
        content_type=file.content_type or "application/octet-stream",
    )
    return ReportResponse.model_validate(report)


@router.get("", response_model=ReportListResponse)
async def list_reports(
    student_id: Optional[int] = Query(None),
    period_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("reports:read")),
    db: DBSession = Depends(),
) -> ReportListResponse:
    """Lista boletines con paginación y filtros."""
    service = _get_service(db)
    items, total = await service.list_reports(
        institution_id=current_user.institution_id,
        student_id=student_id,
        period_id=period_id,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    return ReportListResponse(
        items=[ReportResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: int,
    current_user: User = Depends(require_permission("reports:read")),
    db: DBSession = Depends(),
) -> ReportResponse:
    """Obtiene metadatos de un boletín."""
    service = _get_service(db)
    report = await service.get_by_id(report_id, current_user.institution_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Boletín no encontrado")
    return ReportResponse.model_validate(report)


@router.get("/{report_id}/download", response_model=SignedUrlResponse)
async def download_report(
    report_id: int,
    current_user: User = Depends(require_permission("reports:read")),
    db: DBSession = Depends(),
) -> SignedUrlResponse:
    """Obtiene una URL firmada temporal para descargar el boletín."""
    service = _get_service(db)
    url = await service.get_download_url(report_id, current_user.institution_id)
    return SignedUrlResponse(url=url, expires_in=3600)


@router.put("/{report_id}", response_model=ReportResponse)
async def update_report(
    report_id: int,
    data: ReportUpdate,
    current_user: User = Depends(require_permission("reports:write")),
    db: DBSession = Depends(),
) -> ReportResponse:
    """Actualiza metadatos de un boletín."""
    service = _get_service(db)
    report = await service.get_by_id(report_id, current_user.institution_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Boletín no encontrado")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(report, field, value)

    await db.commit()
    await db.refresh(report)
    return ReportResponse.model_validate(report)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: int,
    current_user: User = Depends(require_permission("reports:write")),
    db: DBSession = Depends(),
) -> None:
    """Elimina lógicamente un boletín (soft delete)."""
    service = _get_service(db)
    ok = await service.soft_delete(report_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Boletín no encontrado")