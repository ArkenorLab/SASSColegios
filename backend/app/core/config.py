from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación, poblada desde variables de entorno.

    Nunca hardcodear valores reales aquí: los defaults son solo para que
    `docker compose up` funcione en desarrollo local con `.env.example`.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://happyface:happyface@postgres:5432/happyface"
    redis_url: str = "redis://redis:6379/0"
    secret_key: str = "change-me-in-env"
    cors_origins_raw: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    # Adaptador de storage local (ver app.infrastructure.storage) — interino
    # hasta que la Fase 16 conecte Oracle Object Storage con credenciales reales.
    storage_local_path: str = "/app/storage"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
