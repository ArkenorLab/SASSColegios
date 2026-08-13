from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    # Swagger UI/ReDoc/el esquema OpenAPI crudo son utilísimos en desarrollo,
    # pero en producción son reconocimiento gratis para quien ataque la API
    # (lista completa de endpoints, schemas de request/response) sin
    # aportar nada a un usuario real de la app — no hay UI pública que los
    # consuma. Deshabilitados fuera de desarrollo (Fase 14 — hardening).
    docs_url = "/docs" if settings.is_development else None
    redoc_url = "/redoc" if settings.is_development else None
    openapi_url = "/openapi.json" if settings.is_development else None
    app = FastAPI(
        title="Happy Face API",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Los security headers (CSP, X-Frame-Options, etc.) se aplican en NGINX,
    # no aquí, para no duplicar/desincronizar configuración (ver ARCHITECTURE.md).
    app.include_router(health_router)
    app.include_router(api_router, prefix="/api/v1")

    return app


app = create_app()
