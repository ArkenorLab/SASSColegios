from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AuditResult
from app.db.models import User
from app.domain.billing import DEFAULT_GRACE_DAYS
from app.repositories import settings as settings_repo
from app.services.audit import record_audit_event

# Única clave de configuración institucional expuesta hoy (ver el
# docstring de `app.db.models.Setting`). `auto_block`/`blocked_actions`
# quedan fijos en sus valores por defecto, nunca editables: la decisión de
# negocio aprobada (ver ARCHITECTURE.md, "política de mora sin bloqueo
# automático") es que la mora solo genera aviso + cartera, nada se bloquea
# todavía — exponer un toggle para algo que ningún código lee sería un
# control que miente sobre lo que hace.
MORA_POLICY_KEY = "mora_policy"


async def get_mora_policy(db: AsyncSession, institution_id: int) -> dict:
    policy = await settings_repo.get_value(db, institution_id, MORA_POLICY_KEY)
    if not policy:
        return {"grace_days": DEFAULT_GRACE_DAYS, "auto_block": False, "blocked_actions": []}
    return {
        "grace_days": int(policy.get("grace_days", DEFAULT_GRACE_DAYS)),
        "auto_block": False,
        "blocked_actions": [],
    }


async def update_mora_policy(
    db: AsyncSession, *, institution_id: int, grace_days: int, actor: User, ip_address: str | None
) -> dict:
    await settings_repo.set_value(
        db,
        institution_id,
        MORA_POLICY_KEY,
        {"grace_days": grace_days, "auto_block": False, "blocked_actions": []},
    )
    await record_audit_event(
        db,
        user_id=actor.id,
        institution_id=institution_id,
        action="mora_policy_updated",
        resource_type="setting",
        resource_id=None,
        ip_address=ip_address,
        result=AuditResult.EXITO,
        extra={"grace_days": grace_days},
    )
    return {"grace_days": grace_days, "auto_block": False, "blocked_actions": []}
