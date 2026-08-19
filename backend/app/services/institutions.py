import re
import secrets

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tokens import generate_token
from app.db.enums import AuditResult, BillingMode, InstitutionType
from app.db.models import Institution, User
from app.domain.files import InvalidFileError, validate_logo_file
from app.infrastructure.email import get_email_sender
from app.infrastructure.storage import get_file_storage
from app.repositories import institutions as institutions_repo
from app.repositories import roles as roles_repo
from app.repositories import users as users_repo
from app.schemas.institution import InstitutionBrandingPublic, InstitutionBrandingUpdate
from app.services import roles as roles_service
from app.services.audit import record_audit_event
from app.services.users import STAFF_ACTIVATION_SALT

# Un slug se usa en la URL (/g/{slug}/login) — minúsculas, números y
# guiones, sin empezar ni terminar en guión.
SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$")


class InstitutionServiceError(Exception):
    pass


class SlugInvalidError(InstitutionServiceError):
    pass


class SlugTakenError(InstitutionServiceError):
    pass


class DirectorEmailTakenError(InstitutionServiceError):
    pass


async def request_institution_signup(
    db: AsyncSession,
    *,
    institution_name: str,
    slug: str,
    institution_type: str,
    director_email: str,
    ip_address: str | None,
) -> None:
    if not SLUG_PATTERN.match(slug):
        raise SlugInvalidError(
            "El identificador solo puede tener minúsculas, números y guiones, "
            "sin empezar ni terminar en guión."
        )
    if await institutions_repo.slug_exists(db, slug):
        raise SlugTakenError(f"Ya existe una institución con el identificador '{slug}'.")
    if await users_repo.get_by_email(db, director_email) is not None:
        raise DirectorEmailTakenError("Ya existe una cuenta con ese correo.")

    institution = Institution(
        name=institution_name,
        slug=slug,
        type=InstitutionType(institution_type),
        billing_mode=BillingMode.PRIVADA,
    )
    db.add(institution)
    await db.flush()

    # Cada institución nueva clona su propio catálogo de 4 roles (Fase 25
    # — antes Role era global, ver auditoría de seguridad) antes de poder
    # resolver "su" DIRECTOR.
    await roles_service.seed_default_roles(db, institution.id)
    role = await roles_repo.get_by_name(db, "DIRECTOR", institution.id)
    assert role is not None, "seed_default_roles() debió crear el rol DIRECTOR recién."

    # Reusa el mismo salt/flujo de activación de personal
    # (app.services.users.activate_staff_account, vía
    # POST /api/v1/auth/activate-staff-account) — ese endpoint no valida
    # que institution_id/role_id existieran antes de la request, así que
    # funciona sin cambios para el primer Director de una institución
    # recién creada en la misma transacción.
    token = generate_token(
        {"email": director_email, "role_id": role.id, "institution_id": institution.id},
        salt=STAFF_ACTIVATION_SALT,
    )
    await get_email_sender().send(
        to=director_email,
        subject="Activa tu institución en Happy Face",
        body=(
            f"Tu institución '{institution_name}' fue creada. Usa este enlace de "
            f"activación para crear tu contraseña (vence en 48 horas): {token}"
        ),
    )
    await record_audit_event(
        db,
        user_id=None,
        institution_id=institution.id,
        action="institution_signup_requested",
        resource_type="institution",
        resource_id=institution.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"name": institution_name, "slug": slug, "director_email": director_email},
    )


async def get_branding_by_slug(db: AsyncSession, slug: str) -> InstitutionBrandingPublic | None:
    institution = await institutions_repo.get_by_slug(db, slug)
    if institution is None:
        return None
    return await InstitutionBrandingPublic.from_model(institution)


async def update_branding(
    db: AsyncSession,
    *,
    institution_id: int,
    fields: InstitutionBrandingUpdate,
    actor: User,
    ip_address: str | None,
) -> Institution:
    institution = await institutions_repo.get_by_id(db, institution_id)
    assert institution is not None, "institution_id viene de la sesión del actor, siempre existe."

    updates = fields.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(institution, key, value)
    if "logo_url" in updates:
        # Pegar (o borrar) una URL a mano es una decisión explícita de no
        # usar el logo subido (Fase 29) — nunca conviven los dos con
        # sentido, ver el comentario en el modelo `Institution`.
        institution.logo_storage_key = None
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution.id,
        action="institution_branding_updated",
        resource_type="institution",
        resource_id=institution.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"fields": sorted(updates)},
    )
    return institution


class LogoUploadError(InstitutionServiceError):
    pass


async def upload_logo(
    db: AsyncSession,
    *,
    institution_id: int,
    content: bytes,
    actor: User,
    ip_address: str | None,
) -> Institution:
    institution = await institutions_repo.get_by_id(db, institution_id)
    assert institution is not None, "institution_id viene de la sesión del actor, siempre existe."

    try:
        validate_logo_file(content)
    except InvalidFileError as exc:
        raise LogoUploadError(str(exc)) from exc

    key = f"institutions/{institution.id}/logo/{secrets.token_hex(16)}"
    await get_file_storage().save(key=key, content=content)

    # Un logo subido de verdad reemplaza cualquier URL pegada a mano
    # (nunca conviven los dos con sentido, ver el modelo `Institution`).
    institution.logo_storage_key = key
    institution.logo_url = None
    await db.flush()

    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution.id,
        action="institution_logo_uploaded",
        resource_type="institution",
        resource_id=institution.id,
        ip_address=ip_address,
        result=AuditResult.EXITO,
    )
    return institution
