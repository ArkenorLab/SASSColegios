from fastapi import APIRouter

from app.api.v1 import (
    academic,
    audit,
    auth,
    billing,
    certificates,
    dashboard,
    enrollments,
    events,
    gallery,
    grading,
    guardians,
    institutions,
    messaging,
    notifications,
    platform,
    reports,
    roles,
    settings,
    students,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(students.router)
api_router.include_router(guardians.router)
api_router.include_router(academic.router)
api_router.include_router(grading.router)
api_router.include_router(enrollments.router)
api_router.include_router(billing.router)
api_router.include_router(reports.router)
api_router.include_router(certificates.router)
api_router.include_router(institutions.router)
api_router.include_router(dashboard.router)
api_router.include_router(events.router)
api_router.include_router(messaging.router)
api_router.include_router(gallery.router)
api_router.include_router(notifications.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(audit.router)
api_router.include_router(platform.router)
api_router.include_router(settings.router)
