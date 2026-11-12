"""Endpoints de matrículas y documentos de matrícula."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.schemas.enrollments import (
    DocumentTypeCreate,
    DocumentTypeResponse,
    EnrollmentCreate,
    EnrollmentDocumentCreate,
    EnrollmentDocumentResponse,
    EnrollmentResponse,
    EnrollmentUpdate,
)
from app.services.enrollments import EnrollmentService

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


def _get_service(db: DBSession) -> EnrollmentService:
    return EnrollmentService(db=db)


# ── Document Types ──
@router.post(
    "/document-types",
    response_model=DocumentTypeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_document_type(
    data: DocumentTypeCreate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> DocumentTypeResponse:
    service = _get_service(db)
    dt = await service.create_document_type(data, current_user.institution_id)
    return DocumentTypeResponse.model_validate(dt)


@router.get("/document-types", response_model=list[DocumentTypeResponse])
async def list_document_types(
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> list[DocumentTypeResponse]:
    service = _get_service(db)
    dts = await service.list_document_types(current_user.institution_id)
    return [DocumentTypeResponse.model_validate(d) for d in dts]


# ── Enrollments ──
@router.post("", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
async def create_enrollment(
    data: EnrollmentCreate,
    current_user: User = Depends(require_permission("enrollments:write")),
    db: DBSession = Depends(),
) -> EnrollmentResponse:
    service = _get_service(db)
    enrollment = await service.create_enrollment(data, current_user.institution_id)
    return EnrollmentResponse.model_validate(enrollment)


@router.get("", response_model=list[EnrollmentResponse])
async def list_enrollments(
    student_id: Optional[int] = Query(None),
    course_id: Optional[int] = Query(None),
    year_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("enrollments:read")),
    db: DBSession = Depends(),
) -> list[EnrollmentResponse]:
    service = _get_service(db)
    items, _ = await service.list_enrollments(
        institution_id=current_user.institution_id,
        student_id=student_id,
        course_id=course_id,
        year_id=year_id,
        status=status,
        page=page,
        page_size=page_size,
    )
    return [EnrollmentResponse.model_validate(e) for e in items]


@router.get("/{enrollment_id}", response_model=EnrollmentResponse)
async def get_enrollment(
    enrollment_id: int,
    current_user: User = Depends(require_permission("enrollments:read")),
    db: DBSession = Depends(),
) -> EnrollmentResponse:
    service = _get_service(db)
    enrollment = await service.get_enrollment(enrollment_id, current_user.institution_id)
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matrícula no encontrada")
    return EnrollmentResponse.model_validate(enrollment)


@router.put("/{enrollment_id}", response_model=EnrollmentResponse)
async def update_enrollment(
    enrollment_id: int,
    data: EnrollmentUpdate,
    current_user: User = Depends(require_permission("enrollments:write")),
    db: DBSession = Depends(),
) -> EnrollmentResponse:
    service = _get_service(db)
    enrollment = await service.update_enrollment(
        enrollment_id, current_user.institution_id, data
    )
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matrícula no encontrada")
    return EnrollmentResponse.model_validate(enrollment)


@router.delete("/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_enrollment(
    enrollment_id: int,
    current_user: User = Depends(require_permission("enrollments:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_enrollment(enrollment_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matrícula no encontrada")


# ── Enrollment Documents ──
@router.post(
    "/{enrollment_id}/documents",
    response_model=EnrollmentDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_enrollment_document(
    enrollment_id: int,
    data: EnrollmentDocumentCreate,
    current_user: User = Depends(require_permission("enrollments:write")),
    db: DBSession = Depends(),
) -> EnrollmentDocumentResponse:
    service = _get_service(db)
    doc = await service.upload_enrollment_document(
        enrollment_id, current_user.institution_id, data
    )
    return EnrollmentDocumentResponse.model_validate(doc)


@router.get(
    "/{enrollment_id}/documents",
    response_model=list[EnrollmentDocumentResponse],
)
async def list_enrollment_documents(
    enrollment_id: int,
    current_user: User = Depends(require_permission("enrollments:read")),
    db: DBSession = Depends(),
) -> list[EnrollmentDocumentResponse]:
    service = _get_service(db)
    docs = await service.list_enrollment_documents(
        enrollment_id, current_user.institution_id
    )
    return [EnrollmentDocumentResponse.model_validate(d) for d in docs]