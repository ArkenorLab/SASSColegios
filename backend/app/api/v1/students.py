"""Endpoints de estudiantes: CRUD, búsqueda con paginación, soft delete."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import (
    AuthServiceDep,
    DBSession,
    require_permission,
    require_auth,
)
from app.db.models import User
from app.schemas.students import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentSearchParams,
    StudentUpdate,
)
from app.services.students import StudentService

router = APIRouter(prefix="/students", tags=["students"])


def _get_student_service(db: DBSession) -> StudentService:
    return StudentService(db=db)


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def create_student(
    data: StudentCreate,
    current_user: User = Depends(require_permission("students:write")),
    db: DBSession = Depends(),
) -> StudentResponse:
    """Crea un nuevo estudiante."""
    service = _get_student_service(db)
    student = await service.create(data, institution_id=current_user.institution_id)
    return StudentResponse.model_validate(student)


@router.get("", response_model=StudentListResponse)
async def list_students(
    params: StudentSearchParams = Depends(),
    current_user: User = Depends(require_permission("students:read")),
    db: DBSession = Depends(),
) -> StudentListResponse:
    """Lista estudiantes con paginación y filtros de búsqueda."""
    service = _get_student_service(db)
    items, total = await service.list(
        institution_id=current_user.institution_id,
        params=params,
    )
    pages = (total + params.page_size - 1) // params.page_size if total > 0 else 0
    return StudentListResponse(
        items=[StudentResponse.model_validate(i) for i in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
        pages=pages,
    )


@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(
    student_id: int,
    current_user: User = Depends(require_permission("students:read")),
    db: DBSession = Depends(),
) -> StudentResponse:
    """Obtiene un estudiante por ID."""
    service = _get_student_service(db)
    student = await service.get_by_id(student_id, current_user.institution_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estudiante no encontrado",
        )
    return StudentResponse.model_validate(student)


@router.put("/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: int,
    data: StudentUpdate,
    current_user: User = Depends(require_permission("students:write")),
    db: DBSession = Depends(),
) -> StudentResponse:
    """Actualiza un estudiante existente."""
    service = _get_student_service(db)
    student = await service.update(student_id, current_user.institution_id, data)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estudiante no encontrado",
        )
    return StudentResponse.model_validate(student)


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: int,
    current_user: User = Depends(require_permission("students:write")),
    db: DBSession = Depends(),
) -> None:
    """Elimina lógicamente un estudiante (soft delete)."""
    service = _get_student_service(db)
    success = await service.soft_delete(student_id, current_user.institution_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estudiante no encontrado",
        )