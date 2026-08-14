import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tokens import generate_token
from app.db.enums import AuditResult, BillingMode, InstitutionType
from app.db.models import Institution
from app.infrastructure.email import get_email_sender
from app.repositories import institutions as institutions_repo
from app.repositories import roles as roles_repo
from app.repositories import users as users_repo
from app.schemas.institution import InstitutionBrandingPublic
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

    # El rol DIRECTOR es global (no por institución, ver
    # backend/app/db/models/rbac.py) — la institución recién creada lo
    # reusa tal cual, igual que cualquier invitación de personal.
    role = await roles_repo.get_by_name(db, "DIRECTOR")
    assert role is not None, "El rol DIRECTOR debe existir (sembrado por scripts/seed.py)."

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
    return InstitutionBrandingPublic.from_model(institution)
