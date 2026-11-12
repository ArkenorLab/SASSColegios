"""Tests de integración para endpoints de estudiantes."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_student_without_auth() -> None:
    response = client.post("/api/v1/students", json={
        "first_name": "Juan",
        "last_name": "Pérez",
        "document_type": "CC",
        "document_number": "12345678",
        "birth_date": "2015-03-15",
    })
    assert response.status_code == 401  # No autenticado


def test_list_students_without_auth() -> None:
    response = client.get("/api/v1/students")
    assert response.status_code == 401  # No autenticado