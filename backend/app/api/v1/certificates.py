from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.core.tokens import generate_token, verify_token
from app.db.models import User
from app.db.session import get_db
from app.repositories import students as students_repo
from app.schemas.certificate import CertificateDownloadResponse, CertificatePeriodPublic
from app.services import certificates as certificates_service
from app.services.authorization import user_can_view_student

router = APIRouter(tags=["certificates"])


@router.get("/students/{student_id}/certificates", response_model=list[CertificatePeriodPublic])
async def list_student_certificates(
    student_id: int,
    user: User = Depends(require_permission("reports:read")),
    db: AsyncSession = Depends(get_db),
) -> list[CertificatePeriodPublic]:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    return await certificates_service.list_certificate_periods(db, student_id)


@router.get(
    "/students/{student_id}/certificates/{academic_year_id}/download-url",
    response_model=CertificateDownloadResponse,
)
async def get_certificate_download_url(
    student_id: int,
    academic_year_id: int,
    user: User = Depends(require_permission("reports:read")),
    db: AsyncSession = Depends(get_db),
) -> CertificateDownloadResponse:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    periods = await certificates_service.list_certificate_periods(db, student_id)
    if not any(p.academic_year_id == academic_year_id for p in periods):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Ese año académico no tiene certificado disponible para este estudiante.",
        )

    token = generate_token(
        {
            "student_id": student_id,
            "academic_year_id": academic_year_id,
            "institution_id": user.institution_id,
        },
        salt=certificates_service.CERTIFICATE_DOWNLOAD_SALT,
    )
    return CertificateDownloadResponse(
        url=f"/api/v1/certificates/download/{token}",
        expires_in=certificates_service.CERTIFICATE_DOWNLOAD_TTL_SECONDS,
    )


@router.get("/certificates/download/{token}")
async def download_certificate(token: str, db: AsyncSession = Depends(get_db)) -> Response:
    """Descarga real vía URL firmada — sin autenticación de sesión, mismo

    principio que `/reports/download/{token}`: la autorización ya se
    validó al emitir la URL (`get_certificate_download_url`), la validez
    del token es la única credencial que hace falta acá. A diferencia de
    boletines, el PDF no está en `FileStorage` — se genera al vuelo en
    cada descarga a partir de los datos que carga el token.
    """
    payload = verify_token(
        token,
        salt=certificates_service.CERTIFICATE_DOWNLOAD_SALT,
        max_age_seconds=certificates_service.CERTIFICATE_DOWNLOAD_TTL_SECONDS,
    )
    if payload is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enlace de descarga inválido o vencido.")

    student = await students_repo.get_by_id(db, payload["institution_id"], payload["student_id"])
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    try:
        content = await certificates_service.generate_certificate_pdf(
            db, student=student, academic_year_id=payload["academic_year_id"]
        )
    except certificates_service.CertificateNotAvailableError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    filename = (
        f"certificado-{student.first_name}-{student.last_name}-{payload['academic_year_id']}.pdf"
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
