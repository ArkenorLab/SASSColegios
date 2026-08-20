import math

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import users as users_repo
from app.schemas.auth import MessageResponse
from app.schemas.user import StaffInviteCreate, UserPage, UserPageMeta, UserPublic, UserStatusUpdate
from app.services import users as users_service

router = APIRouter(prefix="/users", tags=["users"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/invite", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def invite_staff_user(
    payload: StaffInviteCreate,
    request: Request,
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    try:
        await users_service.invite_staff_user(
            db,
            institution_id=require_institution_id(user),
            email=payload.email,
            role_name=payload.role_name,
            actor=user,
            ip_address=_client_ip(request),
        )
    except users_service.AccountAlreadyExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except users_service.InvalidRoleError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return MessageResponse(message="Invitación enviada.")


@router.get("", response_model=UserPage)
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    role: str | None = None,
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> UserPage:
    users, total = await users_repo.search(
        db, require_institution_id(user), page=page, page_size=page_size, role_name=role
    )
    pages = math.ceil(total / page_size) if total else 0
    return UserPage(
        items=[UserPublic.from_model(u) for u in users],
        meta=UserPageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.post("/{user_id}/status", response_model=UserPublic)
async def change_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    request: Request,
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> UserPublic:
    target_user = await users_repo.get_by_id_with_role(db, user_id)
    if target_user is None or target_user.institution_id != user.institution_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado.")

    try:
        updated = await users_service.change_user_status(
            db, user=target_user, target=payload.status, actor=user, ip_address=_client_ip(request)
        )
    except users_service.SelfStatusChangeError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return UserPublic.from_model(updated)


@router.post("/{user_id}/force-password-change", response_model=UserPublic)
async def force_password_change(
    user_id: int,
    request: Request,
    user: User = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> UserPublic:
    target_user = await users_repo.get_by_id_with_role(db, user_id)
    if target_user is None or target_user.institution_id != user.institution_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado.")

    try:
        updated = await users_service.force_password_change(
            db, user=target_user, actor=user, ip_address=_client_ip(request)
        )
    except users_service.SelfPasswordChangeError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    return UserPublic.from_model(updated)
