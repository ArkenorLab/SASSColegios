from fastapi import APIRouter

from app.api.v1 import academic, auth, billing, dashboard, enrollments, guardians, reports, students

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)
api_router.include_router(guardians.router)
api_router.include_router(academic.router)
api_router.include_router(enrollments.router)
api_router.include_router(billing.router)
api_router.include_router(reports.router)
api_router.include_router(dashboard.router)

# El router de dominio (events, messaging, gallery...) se agrega aquí a
# partir de la Fase 12.
