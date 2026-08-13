from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import session as db_session
from app.db.session import get_db
from app.main import app


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncClient, None]:
    """Aísla cada test en su propia transacción con SAVEPOINT, revertida al

    terminar — ningún test deja datos residuales para el siguiente (Fase 13).
    Requiere una base de datos YA migrada y sembrada (ver CONTRIBUTING.md:
    `alembic upgrade head` + `python -m scripts.seed` contra
    `DATABASE_URL`); esto solo aísla lo que cada test crea, no sustituye ese
    paso — la institución/roles/permisos base siguen viviendo fuera de
    cualquier transacción de test.

    Tanto las peticiones HTTP (vía `Depends(get_db)`) como las factories que
    crean datos directamente (`tests/factories.py`, que resuelve
    `app.db.session.AsyncSessionLocal` en cada llamada, nunca al importar)
    quedan atadas a la MISMA conexión y transacción externa, así el
    rollback final deshace absolutamente todo lo que el test escribió —
    incluyendo lo que el código de la app haya confirmado con `commit()`,
    gracias a `join_transaction_mode="create_savepoint"`: cada `commit()`
    de la app solo libera el SAVEPOINT interno y abre uno nuevo, la
    transacción externa sigue abierta hasta el rollback final de este
    fixture.
    """
    connection = await db_session.engine.connect()
    outer_transaction = await connection.begin()
    test_session_factory = async_sessionmaker(
        bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with test_session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(db_session, "AsyncSessionLocal", test_session_factory)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.pop(get_db, None)
    await outer_transaction.rollback()
    await connection.close()
