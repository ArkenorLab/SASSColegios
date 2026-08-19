import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.enums import EnrollmentStatus
from app.db.models import User
from app.db.session import get_db
from app.repositories import academic as academic_repo
from app.repositories import enrollments as enrollments_repo
from app.repositories import guardians as guardians_repo
from app.repositories import students as students_repo
from app.schemas.enrollment import (
    EnrollmentCreate,
    EnrollmentDocumentPublic,
    EnrollmentDocumentStatusUpdate,
    EnrollmentPage,
    EnrollmentPageMeta,
    EnrollmentPublic,
    EnrollmentStatusUpdate,
)
from app.services import enrollments as enrollments_service
from app.services.authorization import user_can_view_enrollment

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("", response_model=EnrollmentPublic, status_code=status.HTTP_201_CREATED)
async def create_enrollment(
    payload: EnrollmentCreate,
    request: Request,
    user: User = Depends(require_permission("enrollments:write")),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentPublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), payload.student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    course = await academic_repo.get_course(db, require_institution_id(user), payload.course_id)
    if course is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Curso no encontrado.")

    try:
        enrollment = await enrollments_service.create_enrollment(
            db,
            student=student,
            course=course,
            academic_year_id=payload.academic_year_id,
            enrolled_by_guardian_id=payload.enrolled_by_guardian_id,
            actor=user,
            ip_address=_client_ip(request),
        )
    except enrollments_service.EnrollmentServiceError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return EnrollmentPublic.from_model(enrollment)


@router.get("", response_model=EnrollmentPage)
async def list_enrollments(
    academic_year_id: int | None = None,
    course_id: int | None = None,
    status_filter: EnrollmentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("enrollments:read")),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentPage:
    guardian_id: int | None = None
    if user.role.name == "PADRE":
        guardian = await guardians_repo.get_by_user_id(db, user.id)
        if guardian is None:
            return EnrollmentPage(
                items=[], meta=EnrollmentPageMeta(page=page, page_size=page_size, total=0, pages=0)
            )
        guardian_id = guardian.id

    enrollments, total = await enrollments_repo.search(
        db,
        institution_id=require_institution_id(user),
        guardian_id=guardian_id,
        academic_year_id=academic_year_id,
        course_id=course_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )

    pages = math.ceil(total / page_size) if total else 0
    return EnrollmentPage(
        items=[EnrollmentPublic.from_model(e) for e in enrollments],
        meta=EnrollmentPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/{enrollment_id}", response_model=EnrollmentPublic)
async def get_enrollment(
    enrollment_id: int,
    user: User = Depends(require_permission("enrollments:read")),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentPublic:
    enrollment = await enrollments_repo.get_by_id(db, require_institution_id(user), enrollment_id)
    if enrollment is None or not await user_can_view_enrollment(db, user, enrollment):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Matrícula no encontrada.")
    return EnrollmentPublic.from_model(enrollment)


@router.post("/{enrollment_id}/status", response_model=EnrollmentPublic)
async def change_enrollment_status(
    enrollment_id: int,
    payload: EnrollmentStatusUpdate,
    request: Request,
    user: User = Depends(require_permission("enrollments:write")),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentPublic:
    enrollment = await enrollments_repo.get_by_id(db, require_institution_id(user), enrollment_id)
    if enrollment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Matrícula no encontrada.")

    try:
        enrollment = await enrollments_service.change_status(
            db,
            enrollment=enrollment,
            target=payload.status,
            actor=user,
            ip_address=_client_ip(request),
        )
    except enrollments_service.InvalidTransitionError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return EnrollmentPublic.from_model(enrollment)


@router.get("/{enrollment_id}/documents", response_model=list[EnrollmentDocumentPublic])
async def list_enrollment_documents(
    enrollment_id: int,
    user: User = Depends(require_permission("enrollments:read")),
    db: AsyncSession = Depends(get_db),
) -> list[EnrollmentDocumentPublic]:
    enrollment = await enrollments_repo.get_by_id(db, require_institution_id(user), enrollment_id)
    if enrollment is None or not await user_can_view_enrollment(db, user, enrollment):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Matrícula no encontrada.")

    documents = await enrollments_repo.list_documents(db, enrollment_id)
    return [EnrollmentDocumentPublic.from_model(d) for d in documents]


@router.post(
    "/{enrollment_id}/documents/{document_type_id}/status", response_model=EnrollmentDocumentPublic
)
async def update_enrollment_document_status(
    enrollment_id: int,
    document_type_id: int,
    payload: EnrollmentDocumentStatusUpdate,
    request: Request,
    user: User = Depends(require_permission("enrollments:write")),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentDocumentPublic:
    enrollment = await enrollments_repo.get_by_id(db, require_institution_id(user), enrollment_id)
    if enrollment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Matrícula no encontrada.")

    document = await enrollments_repo.get_document(db, enrollment_id, document_type_id)
    if document is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Documento no encontrado para esta matrícula."
        )

    await enrollments_service.update_document_status(
        db, document=document, status=payload.status, actor=user, ip_address=_client_ip(request)
    )

    document_with_type = await enrollments_repo.get_document_with_type(
        db, enrollment_id, document_type_id
    )
    assert document_with_type is not None
    return EnrollmentDocumentPublic.from_model(document_with_type)
