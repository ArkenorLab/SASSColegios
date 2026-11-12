from fastapi import APIRouter

from app.api.v1.academic import router as academic_router
from app.api.v1.auth import router as auth_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.events import router as events_router
from app.api.v1.enrollments import router as enrollments_router
from app.api.v1.financial import router as financial_router
from app.api.v1.gallery import router as gallery_router
from app.api.v1.guardians import router as guardians_router
from app.api.v1.messaging import router as messaging_router
from app.api.v1.reports import router as reports_router
from app.api.v1.students import router as students_router

api_router = APIRouter()

# Los routers de dominio se agregan aquí, uno por módulo, a partir de la Fase 4.
api_router.include_router(auth_router)
api_router.include_router(students_router)
api_router.include_router(guardians_router)
api_router.include_router(academic_router)
api_router.include_router(enrollments_router)
api_router.include_router(financial_router)
api_router.include_router(reports_router)
api_router.include_router(dashboard_router)
api_router.include_router(events_router)
api_router.include_router(messaging_router)
api_router.include_router(gallery_router)