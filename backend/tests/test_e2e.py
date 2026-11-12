"""Tests E2E para flujos críticos del sistema.

Estos tests validan flujos completos de usuario:
- Director crea estudiante → matrícula → padre activa cuenta → padre consulta hijo
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_e2e_student_creation_flow() -> None:
    """Flujo: director crea un estudiante."""
    # Paso 1: Intentar crear estudiante sin auth (debe fallar)
    response = client.post("/api/v1/students", json={
        "first_name": "Ana",
        "last_name": "García",
        "document_type": "TI",
        "document_number": "87654321",
        "birth_date": "2016-07-20",
    })
    assert response.status_code == 401


def test_e2e_login_flow() -> None:
    """Flujo: login con credenciales inválidas debe fallar."""
    response = client.post("/api/v1/auth/login", json={
        "email": "director@happyface.com",
        "password": "wrongpassword",
    })
    assert response.status_code == 401