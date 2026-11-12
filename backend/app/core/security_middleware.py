"""Middleware de seguridad: headers de protección, rate limiting básico y auditoría."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from time import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.db.models import AuditLog
from app.db.session import AsyncSessionLocal

settings = get_settings()

# Rate limiting en memoria (por IP y endpoint) — complementa NGINX
_rate_limits: dict[str, list[float]] = defaultdict(list)

# Endpoints que requieren rate limiting más estricto
STRICT_ENDPOINTS = {"/api/v1/auth/login", "/api/v1/auth/activate", "/api/v1/auth/reset-password"}
STRICT_LIMIT = 5  # requests por minuto
GENERAL_LIMIT = 60  # requests por minuto


class SecurityMiddleware(BaseHTTPMiddleware):
    """Aplica headers de seguridad, rate limiting y registro de auditoría."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time()

        # ── Rate limiting ──
        client_ip = request.client.host if request.client else "unknown"
        key = f"{client_ip}:{request.url.path}"
        now = time()
        _rate_limits[key] = [t for t in _rate_limits[key] if now - t < 60]

        limit = STRICT_LIMIT if request.url.path in STRICT_ENDPOINTS else GENERAL_LIMIT
        if len(_rate_limits[key]) >= limit:
            return Response(
                content='{"detail":"Demasiadas solicitudes. Intente más tarde."}',
                status_code=429,
                media_type="application/json",
            )
        _rate_limits[key].append(now)

        # ── Ejecutar request ──
        response = await call_next(request)

        # ── Headers de seguridad ──
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if not settings.is_development:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        process_time = (time() - start) * 1000
        response.headers["X-Process-Time"] = f"{process_time:.2f}ms"

        # ── Auditoría (best effort, sin bloquear) ──
        try:
            async with AsyncSessionLocal() as session:
                session.add(AuditLog(
                    action=f"{request.method} {request.url.path}",
                    resource_type="api",
                    resource_id=None,
                    ip_address=client_ip,
                    user_agent=request.headers.get("user-agent"),
                    result="success" if response.status_code < 400 else "error",
                    details=None,
                ))
                await session.commit()
        except Exception:
            pass

        return response