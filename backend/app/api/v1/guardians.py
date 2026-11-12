"""Endpoints de padres/acudientes: CRUD, vinculación con estudiantes, cuentas."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import (
    AuthServiceDep,
    DBSession,
    require_permission,
)
from app.db.models import User
from app.schemas.guardians import (
    GuardianCreate,
    GuardianListResponse,
    GuardianResponse,
    GuardianSearchParams,
    GuardianUpdate,
    StudentGuardianLink,
)
from app.services.guardians import GuardianService

router = APIRouter(prefix="/guardians", tags=["guardians"])


def _get_guardian_service(db: DBSession) -> GuardianService:
    return GuardianService(db=db)


@router.post("", response_model=GuardianResponse, status_code=status.HTTP_201_CREATED)
async def create_guardian(
    data: GuardianCreate,
    current_user: User = Depends(require_permission("guardians:write")),
    db: DBSession = Depends(),
) -> GuardianResponse:
    """Crea un nuevo padre/acudiente."""
    service = _get_guardian_service(db)
    guardian = await service.create(data, institution_id=current_user.institution_id)
    return GuardianResponse.model_validate(guardian)


@router.get("", response_model=GuardianListResponse)
async def list_guardians(
    params: GuardianSearchParams = Depends(),
    current_user: User = Depends(require_permission("guardians:read")),
    db: DBSession = Depends(),
) -> GuardianListResponse:
    """Lista padres/acudientes con paginación y búsqueda."""
    service = _get_guardian_service(db)
    items, total = await service.list(
        institution_id=current_user.institution_id,
        params=params,
    )
    pages = (total + params.page_size - 1) // params.page_size if total > 0 else 0
    return GuardianListResponse(
        items=[GuardianResponse.model_validate(i) for i in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
        pages=pages,
    )


@router.get("/{guardian_id}", response_model=GuardianResponse)
async def get_guardian(
    guardian_id: int,
    current_user: User = Depends(require_permission("guardians:read")),
    db: DBSession = Depends(),
) -> GuardianResponse:
    """Obtiene un padre/acudiente por ID."""
    service = _get_guardian_service(db)
    guardian = await service.get_by_id(guardian_id, current_user.institution_id)
    if guardian is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tutor no encontrado",
        )
    return GuardianResponse.model_validate(guardian)


@router.put("/{guardian_id}", response_model=GuardianResponse)
async def update_guardian(
    guardian_id: int,
    data: GuardianUpdate,
    current_user: User = Depends(require_permission("guardians:write")),
    db: DBSession = Depends(),
) -> GuardianResponse:
    """Actualiza un padre/acudiente existente."""
    service = _get_guardian_service(db)
    guardian = await service.update(guardian_id, current_user.institution_id, data)
    if guardian is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tutor no encontrado",
        )
    return GuardianResponse.model_validate(guardian)


@router.delete("/{guardian_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_guardian(
    guardian_id: int,
    current_user: User = Depends(require_permission("guardians:write")),
    db: DBSession = Depends(),
) -> None:
    """Elimina lógicamente un padre/acudiente (soft delete)."""
    service = _get_guardian_service(db)
    success = await service.soft_delete(guardian_id, current_user.institution_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tutor no encontrado",
        )


@router.post("/{guardian_id}/students", status_code=status.HTTP_201_CREATED)
async def link_student_to_guardian(
    guardian_id: int,
    link: StudentGuardianLink,
    current_user: User = Depends(require_permission("guardians:write")),
    db: DBSession = Depends(),
) -> dict:
    """Vincula un estudiante con un tutor."""
    service = _get_guardian_service(db)
    await service.link_student(
        student_id=link.student_id,
        guardian_id=guardian_id,
        link=link,
        institution_id=current_user.institution_id,
    )
    return {"message": "Estudiante vinculado al tutor"}


@router.get("/{guardian_id}/students")
async def get_guardian_students(
    guardian_id: int,
    current_user: User = Depends(require_permission("guardians:read")),
    db: DBSession = Depends(),
) -> list[dict]:
    """Obtiene los estudiantes de un tutor."""
    service = _get_guardian_service(db)
    students = await service.get_students_for_guardian(
        guardian_id, current_user.institution_id
    )
    return [
        {
            "id": s.id,
            "first_name": s.first_name,
            "last_name": s.last_name,
            "document_number": s.document_number,
            "status": s.status,
        }
        for s in students
    ]


@router.post("/{guardian_id}/user-account", status_code=status.HTTP_201_CREATED)
async def create_guardian_user_account(
    guardian_id: int,
    email: str,
    password: str,
    current_user: User = Depends(require_permission("users:write")),
    db: DBSession = Depends(),
) -> dict:
    """Crea una cuenta de usuario para un tutor."""
    service = _get_guardian_service(db)
    from app.db.models import Role
    from sqlalchemy import select

    # Obtener rol de parent
    result = await db.execute(select(Role).where(Role.name == "parent"))
    role = result.scalar_one_or_none()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rol 'parent' no encontrado",
        )

    user = await service.create_user_account(
        guardian_id=guardian_id,
        institution_id=current_user.institution_id,
        email=email,
        password=password,
        role_id=role.id,
    )
    return {
        "user_id": user.id,
        "email": user.email,
        "message": "Cuenta creada. Se envió enlace de activación.",
    }