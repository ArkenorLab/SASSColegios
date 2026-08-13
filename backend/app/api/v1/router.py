from fastapi import APIRouter

from app.api.v1 import auth, guardians, students

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)
api_router.include_router(guardians.router)

# Los routers de dominio (enrollments, payments, reports...) se agregan aquí
# a partir de la Fase 7 en adelante, uno por módulo.
