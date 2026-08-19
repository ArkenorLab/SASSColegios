import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import guardians as guardians_repo
from app.schemas.guardian import (
    CreateAccountResponse,
    GuardianCreate,
    GuardianPage,
    GuardianPageMeta,
    GuardianPublic,
    GuardianUpdate,
)
from app.services import guardians as guardians_service

router = APIRouter(prefix="/guardians", tags=["guardians"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("", response_model=GuardianPublic, status_code=status.HTTP_201_CREATED)
async def create_guardian(
    payload: GuardianCreate,
    request: Request,
    user: User = Depends(require_permission("guardians:write")),
    db: AsyncSession = Depends(get_db),
) -> GuardianPublic:
    try:
        guardian = await guardians_service.create_guardian(
            db,
            institution_id=require_institution_id(user),
            actor=user,
            ip_address=_client_ip(request),
            fields=payload.model_dump(),
        )
    except guardians_service.DuplicateGuardianError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return GuardianPublic.from_model(guardian)


@router.get("", response_model=GuardianPage)
async def list_guardians(
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_permission("guardians:read")),
    db: AsyncSession = Depends(get_db),
) -> GuardianPage:
    guardians, total = await guardians_repo.search(
        db, institution_id=require_institution_id(user), q=q, page=page, page_size=page_size
    )
    pages = math.ceil(total / page_size) if total else 0
    return GuardianPage(
        items=[GuardianPublic.from_model(g) for g in guardians],
        meta=GuardianPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/me", response_model=GuardianPublic)
async def get_my_guardian_profile(
    user: User = Depends(require_permission("guardians:read_self")),
    db: AsyncSession = Depends(get_db),
) -> GuardianPublic:
    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No tienes un perfil de acudiente.")
    return GuardianPublic.from_model(guardian)


@router.patch("/me", response_model=GuardianPublic)
async def update_my_guardian_profile(
    payload: GuardianUpdate,
    request: Request,
    user: User = Depends(require_permission("guardians:write_self")),
    db: AsyncSession = Depends(get_db),
) -> GuardianPublic:
    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No tienes un perfil de acudiente.")

    guardian = await guardians_service.update_guardian(
        db,
        guardian=guardian,
        actor=user,
        ip_address=_client_ip(request),
        fields=payload.model_dump(exclude_unset=True),
    )
    return GuardianPublic.from_model(guardian)


@router.get("/{guardian_id}", response_model=GuardianPublic)
async def get_guardian(
    guardian_id: int,
    user: User = Depends(require_permission("guardians:read")),
    db: AsyncSession = Depends(get_db),
) -> GuardianPublic:
    guardian = await guardians_repo.get_by_id(db, require_institution_id(user), guardian_id)
    if guardian is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Acudiente no encontrado.")
    return GuardianPublic.from_model(guardian)


@router.patch("/{guardian_id}", response_model=GuardianPublic)
async def update_guardian(
    guardian_id: int,
    payload: GuardianUpdate,
    request: Request,
    user: User = Depends(require_permission("guardians:write")),
    db: AsyncSession = Depends(get_db),
) -> GuardianPublic:
    guardian = await guardians_repo.get_by_id(db, require_institution_id(user), guardian_id)
    if guardian is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Acudiente no encontrado.")

    guardian = await guardians_service.update_guardian(
        db,
        guardian=guardian,
        actor=user,
        ip_address=_client_ip(request),
        fields=payload.model_dump(exclude_unset=True),
    )
    return GuardianPublic.from_model(guardian)


@router.post("/{guardian_id}/create-account", response_model=CreateAccountResponse)
async def create_guardian_account(
    guardian_id: int,
    request: Request,
    user: User = Depends(require_permission("guardians:write")),
    db: AsyncSession = Depends(get_db),
) -> CreateAccountResponse:
    guardian = await guardians_repo.get_by_id(db, require_institution_id(user), guardian_id)
    if guardian is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Acudiente no encontrado.")

    try:
        await guardians_service.request_account_creation(
            db, guardian=guardian, actor=user, ip_address=_client_ip(request)
        )
    except guardians_service.GuardianServiceError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return CreateAccountResponse(message="Enlace de activación enviado.")
