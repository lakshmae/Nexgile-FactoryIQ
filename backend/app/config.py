import os
from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))


class Settings(BaseSettings):
    APP_NAME: str = "Nexgile-FactoryIQ Manufacturing Excellence Portal"
    APP_ENV: str = "production" if IS_VERCEL else "development"
    DEBUG: bool = not IS_VERCEL
    DATABASE_URL: str = (
        "sqlite:////tmp/factoryiq.db"
        if IS_VERCEL
        else f"sqlite:///{(BASE_DIR / 'factoryiq.db').as_posix()}"
    )
    SECRET_KEY: str = "factoryiq-dev-jwt-secret-key-2026-change-in-prod-9f8e7d6c5b4a"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    UPLOAD_DIR: str = "/tmp/uploads" if IS_VERCEL else str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 20
    CORS_ORIGINS: str = "*" if IS_VERCEL else "http://localhost:5173,http://127.0.0.1:5173"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = BASE_DIR / path
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
