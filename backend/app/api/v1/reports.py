from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.core.tokens import verify_token
from app.db.models import User
from app.db.session import get_db
from app.domain.files import InvalidFileError, detect_content_type, validate_report_file
from app.infrastructure.storage import (
    DEFAULT_DOWNLOAD_URL_TTL_SECONDS,
    REPORT_DOWNLOAD_SALT,
    get_file_storage,
)
from app.repositories import academic as academic_repo
from app.repositories import reports as reports_repo
from app.repositories import students as students_repo
from app.schemas.report import ReportDownloadResponse, ReportPublic
from app.services import reports as reports_service
from app.services.authorization import user_can_view_report

router = APIRouter(tags=["reports"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/reports", response_model=ReportPublic, status_code=status.HTTP_201_CREATED)
async def upload_report(
    request: Request,
    student_id: int = Form(...),
    academic_year_id: int = Form(...),
    academic_period_id: int = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(require_permission("reports:write")),
    db: AsyncSession = Depends(get_db),
) -> ReportPublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    academic_year = await academic_repo.get_academic_year(
        db, require_institution_id(user), academic_year_id
    )
    if academic_year is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Año académico no encontrado.")

    period = await academic_repo.get_period(db, academic_year_id, academic_period_id)
    if period is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Periodo no encontrado para ese año.")

    content = await file.read()
    try:
        validate_report_file(content)
    except InvalidFileError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    report = await reports_service.upload_report(
        db,
        student=student,
        academic_year_id=academic_year_id,
        academic_period_id=academic_period_id,
        content=content,
        actor=user,
        ip_address=_client_ip(request),
    )
    return ReportPublic.from_model(report)


@router.get("/reports/{report_id}/download-url", response_model=ReportDownloadResponse)
async def get_report_download_url(
    report_id: int,
    user: User = Depends(require_permission("reports:read")),
    db: AsyncSession = Depends(get_db),
) -> ReportDownloadResponse:
    report = await reports_repo.get_by_id(db, require_institution_id(user), report_id)
    if report is None or not await user_can_view_report(db, user, report):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Boletín no encontrado.")

    url = await get_file_storage().generate_download_url(
        key=report.file_url,
        download_path="/api/v1/reports/download",
        salt=REPORT_DOWNLOAD_SALT,
    )
    return ReportDownloadResponse(url=url, expires_in=DEFAULT_DOWNLOAD_URL_TTL_SECONDS)


@router.get("/reports/download/{token}")
async def download_report(token: str) -> Response:
    """Descarga real vía URL firmada — sin autenticación de sesión a

    propósito: la autorización ya se validó al emitir la URL
    (`get_report_download_url`), igual que una URL prefirmada real de
    Object Storage. La validez del token es la única credencial que hace
    falta acá.
    """
    payload = verify_token(
        token, salt=REPORT_DOWNLOAD_SALT, max_age_seconds=DEFAULT_DOWNLOAD_URL_TTL_SECONDS
    )
    if payload is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enlace de descarga inválido o vencido.")

    try:
        content = await get_file_storage().read(key=payload["key"])
    except FileNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Archivo no encontrado.") from exc

    content_type = detect_content_type(content)
    return Response(content=content, media_type=content_type)
