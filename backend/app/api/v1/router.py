from fastapi import APIRouter

from app.api.v1 import auth

api_router = APIRouter()
api_router.include_router(auth.router)

# Los routers de dominio (students, enrollments, payments, reports...) se
# agregan aquí a partir de la Fase 5 en adelante, uno por módulo.
