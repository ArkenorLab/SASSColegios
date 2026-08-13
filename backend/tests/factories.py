import secrets

from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.enums import UserStatus
from app.db.models import Institution, Role, User
from app.db.session import AsyncSessionLocal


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
    """
    async with AsyncSessionLocal() as session:
        institution = (await session.execute(select(Institution))).scalars().first()
        role = (await session.execute(select(Role).where(Role.name == role_name))).scalar_one()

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


async def login(client: AsyncClient, user: User, password: str) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": password}
    )
    assert response.status_code == 200, response.text
