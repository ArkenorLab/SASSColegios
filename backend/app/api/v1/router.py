from fastapi import APIRouter

from app.api.v1 import academic, auth, enrollments, guardians, students

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)
api_router.include_router(guardians.router)
api_router.include_router(academic.router)
api_router.include_router(enrollments.router)

# Los routers de dominio (payments, reports...) se agregan aquí a partir de
# la Fase 8 en adelante, uno por módulo.
