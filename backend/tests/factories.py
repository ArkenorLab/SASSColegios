import secrets

from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db import session as db_session
from app.db.enums import UserStatus
from app.db.models import Institution, Role, User


async def create_user(
    *,
    password: str,
    role_name: str = "PADRE",
    status: UserStatus = UserStatus.ACTIVO,
    must_change_password: bool = False,
) -> User:
    """Crea un usuario de prueba contra la base real configurada por

    DATABASE_URL. Asume que `scripts.seed` ya corrió (roles/institución
    existentes) — ver orden de pasos en `.github/workflows/ci.yml`.

    Resuelve `db_session.AsyncSessionLocal` en cada llamada (no la importa
    por nombre) a propósito: el fixture `client` de `conftest.py` la
    reemplaza por una fábrica atada a la transacción de ese test — importar
    el nombre directamente capturaría la referencia original y el rollback
    de aislamiento entre tests no aplicaría a lo que esta función crea.
    """
    async with db_session.AsyncSessionLocal() as session:
        institution = (
            (await session.execute(select(Institution).order_by(Institution.id))).scalars().first()
        )
        role = (
            await session.execute(
                select(Role).where(Role.name == role_name, Role.institution_id == institution.id)
            )
        ).scalar_one()

        user = User(
            institution_id=institution.id,
            email=f"test-{secrets.token_hex(8)}@example.internal",
            password_hash=hash_password(password),
            role_id=role.id,
            status=status,
            must_change_password=must_change_password,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


async def create_superadmin_user(*, password: str) -> User:
    """Igual que `create_user` pero para el rol SUPERADMIN de plataforma

    (Fase 33) — sin institución, a propósito (ver `app.services.roles.
    seed_platform_role`). Asume que `scripts.seed` ya corrió ese seed
    global al menos una vez.
    """
    async with db_session.AsyncSessionLocal() as session:
        role = (
            await session.execute(
                select(Role).where(Role.name == "SUPERADMIN", Role.institution_id.is_(None))
            )
        ).scalar_one()

        user = User(
            institution_id=None,
            email=f"test-superadmin-{secrets.token_hex(8)}@example.internal",
            password_hash=hash_password(password),
            role_id=role.id,
            status=UserStatus.ACTIVO,
            must_change_password=False,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


async def login(client: AsyncClient, user: User, password: str) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": password}
    )
    assert response.status_code == 200, response.text


async def create_academic_year(client: AsyncClient, **overrides: object) -> dict:
    """Crea un año académico con un `year` aleatorio, reintentando ante un

    409 por colisión — la base de dev/CI persiste entre corridas y varios
    archivos de test dibujan del mismo rango (2000-9999, límite del schema),
    así que una colisión ocasional es esperable, no un bug.
    """
    for _ in range(10):
        year = 2000 + secrets.randbelow(8000)
        payload: dict[str, object] = {
            "year": year,
            "start_date": f"{year}-01-15",
            "end_date": f"{year}-11-30",
        }
        payload.update(overrides)
        response = await client.post("/api/v1/academic-years", json=payload)
        if response.status_code == 409:
            continue
        assert response.status_code == 201, response.text
        return response.json()
    raise RuntimeError("No se pudo crear un año académico único tras varios intentos.")
