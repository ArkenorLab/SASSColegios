from fastapi import APIRouter

from app.api.v1 import auth, students

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)

# Los routers de dominio (guardians, enrollments, payments, reports...) se
# agregan aquí a partir de la Fase 6 en adelante, uno por módulo.
