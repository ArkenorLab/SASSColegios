from fastapi import APIRouter

from app.api.v1 import (
    academic,
    auth,
    billing,
    dashboard,
    enrollments,
    events,
    gallery,
    guardians,
    messaging,
    reports,
    students,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)
api_router.include_router(guardians.router)
api_router.include_router(academic.router)
api_router.include_router(enrollments.router)
api_router.include_router(billing.router)
api_router.include_router(reports.router)
api_router.include_router(dashboard.router)
api_router.include_router(events.router)
api_router.include_router(messaging.router)
api_router.include_router(gallery.router)
