"""Adaptadores de infraestructura (storage, email, cache)."""

from app.infrastructure.storage import StorageService  # noqa: F401

__all__ = ["StorageService"]