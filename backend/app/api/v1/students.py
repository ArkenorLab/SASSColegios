import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.enums import StudentStatus
from app.db.models import User
from app.db.session import get_db
from app.domain.billing import summarize_charge
from app.repositories import billing as billing_repo
from app.repositories import enrollments as enrollments_repo
from app.repositories import guardians as guardians_repo
from app.repositories import reports as reports_repo
from app.repositories import student_guardians as student_guardians_repo
from app.repositories import students as students_repo
from app.schemas.auth import MessageResponse
from app.schemas.billing import TuitionChargePublic
from app.schemas.enrollment import EnrollmentPublic
from app.schemas.guardian import GuardianPublic, StudentGuardianLinkCreate, StudentGuardianPublic
from app.schemas.report import ReportPublic
from app.schemas.student import (
    PageMeta,
    StudentCreate,
    StudentListItem,
    StudentPage,
    StudentPublic,
    StudentStatusUpdate,
    StudentUpdate,
)
from app.services import billing as billing_service
from app.services import guardians as guardians_service
from app.services import students as students_service
from app.services.authorization import user_can_view_student

router = APIRouter(prefix="/students", tags=["students"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("", response_model=StudentPublic, status_code=status.HTTP_201_CREATED)
async def create_student(
    payload: StudentCreate,
    request: Request,
    user: User = Depends(require_permission("students:write")),
    db: AsyncSession = Depends(get_db),
) -> StudentPublic:
    try:
        student = await students_service.create_student(
            db,
            institution_id=require_institution_id(user),
            actor=user,
            ip_address=_client_ip(request),
            fields=payload.model_dump(),
        )
    except students_service.DuplicateStudentError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return StudentPublic.from_model(student)


@router.get("", response_model=StudentPage)
async def list_students(
    q: str | None = None,
    status_filter: StudentStatus | None = Query(default=None, alias="status"),
    min_age: int | None = Query(default=None, ge=0),
    max_age: int | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("students:read")),
    db: AsyncSession = Depends(get_db),
) -> StudentPage:
    # Un acudiente solo ve a sus hijos (nunca a todo el listado de la
    # institución) — mismo principio que `user_can_view_student`. La decisión
    # de aplicar el filtro es por ROL, no por si existe un `Guardian`: un
    # padre sin `Guardian` vinculado debe ver una lista vacía, no la lista
    # completa sin filtrar.
    guardian_id: int | None = None
    if user.role.name == "PADRE":
        guardian = await guardians_repo.get_by_user_id(db, user.id)
        if guardian is None:
            return StudentPage(
                items=[], meta=PageMeta(page=page, page_size=page_size, total=0, pages=0)
            )
        guardian_id = guardian.id

    # Un ESTUDIANTE (Fase 38) solo se ve a sí mismo — nunca al resto de la
    # institución. A diferencia de PADRE, no hay filtro de `search` posible
    # (no hay una tabla intermedia con la que unir), así que se resuelve
    # aparte en vez de forzar ese caso dentro de `students_repo.search`.
    if user.role.name == "ESTUDIANTE":
        student = await students_repo.get_by_user_id(db, user.id)
        items = [StudentListItem.from_model(student)] if student is not None else []
        return StudentPage(
            items=items,
            meta=PageMeta(page=1, page_size=page_size, total=len(items), pages=1 if items else 0),
        )

    students, total = await students_repo.search(
        db,
        institution_id=require_institution_id(user),
        guardian_id=guardian_id,
        q=q,
        status=status_filter,
        min_age=min_age,
        max_age=max_age,
        page=page,
        page_size=page_size,
    )

    pages = math.ceil(total / page_size) if total else 0
    return StudentPage(
        items=[StudentListItem.from_model(s) for s in students],
        meta=PageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/{student_id}", response_model=StudentPublic)
async def get_student(
    student_id: int,
    user: User = Depends(require_permission("students:read")),
    db: AsyncSession = Depends(get_db),
) -> StudentPublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)

    # 404 (no 403) cuando el estudiante existe pero no es accesible: no le
    # confirmamos a un usuario no autorizado que el recurso existe.
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    return StudentPublic.from_model(student)


@router.patch("/{student_id}", response_model=StudentPublic)
async def update_student(
    student_id: int,
    payload: StudentUpdate,
    request: Request,
    user: User = Depends(require_permission("students:write")),
    db: AsyncSession = Depends(get_db),
) -> StudentPublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    fields = payload.model_dump(exclude_unset=True)

    if "doc_number" in fields or "doc_type" in fields:
        doc_type = fields.get("doc_type", student.doc_type)
        doc_number = fields.get("doc_number", student.doc_number)
        if doc_number:
            existing = await students_repo.get_by_document(
                db, require_institution_id(user), doc_type, doc_number
            )
            if existing is not None and existing.id != student.id:
                raise HTTPException(
                    status.HTTP_409_CONFLICT, "Ya existe un estudiante con ese documento."
                )

    student = await students_service.update_student(
        db, student=student, actor=user, ip_address=_client_ip(request), fields=fields
    )
    return StudentPublic.from_model(student)


@router.post("/{student_id}/status", response_model=StudentPublic)
async def change_student_status(
    student_id: int,
    payload: StudentStatusUpdate,
    request: Request,
    user: User = Depends(require_permission("students:write")),
    db: AsyncSession = Depends(get_db),
) -> StudentPublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    try:
        student = await students_service.change_status(
            db, student=student, target=payload.status, actor=user, ip_address=_client_ip(request)
        )
    except students_service.InvalidTransitionError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return StudentPublic.from_model(student)


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: int,
    request: Request,
    user: User = Depends(require_permission("students:write")),
    db: AsyncSession = Depends(get_db),
) -> None:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    try:
        await students_service.soft_delete_student(
            db, student=student, actor=user, ip_address=_client_ip(request)
        )
    except students_service.StudentServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc


@router.post("/{student_id}/create-account", response_model=MessageResponse)
async def create_student_account(
    student_id: int,
    request: Request,
    user: User = Depends(require_permission("students:write")),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    try:
        await students_service.request_account_creation(
            db, student=student, actor=user, ip_address=_client_ip(request)
        )
    except students_service.StudentServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return MessageResponse(message="Enlace de activación enviado.")


@router.get("/{student_id}/guardians", response_model=list[StudentGuardianPublic])
async def list_student_guardians(
    student_id: int,
    user: User = Depends(require_permission("students:read")),
    db: AsyncSession = Depends(get_db),
) -> list[StudentGuardianPublic]:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    links = await student_guardians_repo.list_for_student(db, student_id)
    return [StudentGuardianPublic.from_model(link) for link in links]


@router.post(
    "/{student_id}/guardians",
    response_model=StudentGuardianPublic,
    status_code=status.HTTP_201_CREATED,
)
async def link_guardian_to_student(
    student_id: int,
    payload: StudentGuardianLinkCreate,
    request: Request,
    user: User = Depends(require_permission("guardians:write")),
    db: AsyncSession = Depends(get_db),
) -> StudentGuardianPublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    guardian = await guardians_repo.get_by_id(db, require_institution_id(user), payload.guardian_id)
    if guardian is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Acudiente no encontrado.")

    try:
        link = await guardians_service.link_student_guardian(
            db,
            student=student,
            guardian=guardian,
            relationship_type=payload.relationship_type,
            is_primary_contact=payload.is_primary_contact,
            financial_responsible=payload.financial_responsible,
            can_pickup=payload.can_pickup,
            actor=user,
            ip_address=_client_ip(request),
        )
    except guardians_service.DuplicateLinkError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return StudentGuardianPublic(
        guardian=GuardianPublic.from_model(guardian),
        relationship_type=link.relationship_type,
        is_primary_contact=link.is_primary_contact,
        financial_responsible=link.financial_responsible,
        can_pickup=link.can_pickup,
    )


@router.delete("/{student_id}/guardians/{guardian_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_guardian_from_student(
    student_id: int,
    guardian_id: int,
    request: Request,
    user: User = Depends(require_permission("guardians:write")),
    db: AsyncSession = Depends(get_db),
) -> None:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    link = await student_guardians_repo.get_link(db, student_id, guardian_id)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vínculo no encontrado.")

    await guardians_service.unlink_student_guardian(
        db, link=link, actor=user, ip_address=_client_ip(request)
    )


@router.get("/{student_id}/enrollments", response_model=list[EnrollmentPublic])
async def list_student_enrollments(
    student_id: int,
    user: User = Depends(require_permission("enrollments:read")),
    db: AsyncSession = Depends(get_db),
) -> list[EnrollmentPublic]:
    """Historial de matrículas del estudiante (sección 13: 2026→Jardín,

    2027→Transición, ...) — un registro por año académico.
    """
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    enrollments = await enrollments_repo.list_for_student(db, student_id)
    return [EnrollmentPublic.from_model(e) for e in enrollments]


@router.get("/{student_id}/charges", response_model=list[TuitionChargePublic])
async def list_student_charges(
    student_id: int,
    user: User = Depends(require_permission("payments:read")),
    db: AsyncSession = Depends(get_db),
) -> list[TuitionChargePublic]:
    """Estado de cuenta del estudiante: todas sus mensualidades con saldo y

    estado ya calculados (sección 16/17 del requerimiento).
    """
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    grace_days = await billing_service.get_grace_days(db, require_institution_id(user))
    charges = await billing_repo.list_for_student(db, student_id)
    return [
        TuitionChargePublic.from_model(c, summarize_charge(c, grace_days=grace_days))
        for c in charges
    ]


@router.get("/{student_id}/reports", response_model=list[ReportPublic])
async def list_student_reports(
    student_id: int,
    user: User = Depends(require_permission("reports:read")),
    db: AsyncSession = Depends(get_db),
) -> list[ReportPublic]:
    """Historial de boletines del estudiante, versiones incluidas (sección

    20 del requerimiento: nunca se sobreescribe, se conserva todo).
    """
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    reports = await reports_repo.list_for_student(db, student_id)
    return [ReportPublic.from_model(r) for r in reports]
