from fastapi import APIRouter

from app.api.v1 import academic, auth, billing, enrollments, guardians, students

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)
api_router.include_router(guardians.router)
api_router.include_router(academic.router)
api_router.include_router(enrollments.router)
api_router.include_router(billing.router)

# El router de dominio (reports...) se agrega aquí a partir de la Fase 9.
