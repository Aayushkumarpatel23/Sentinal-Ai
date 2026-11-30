"""Core configuration for SENTINEL AI backend."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings

# Project root: .../sentinel-ai
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
MODELS_DIR = PROJECT_ROOT / "models"
STORAGE_DIR = PROJECT_ROOT / "storage"

# Redirect Ultralytics & InsightFace caches inside project models directory
os.environ.setdefault("YOLO_CONFIG_DIR", str(MODELS_DIR / "ultralytics_cfg"))
os.environ.setdefault("INSIGHTFACE_HOME", str(MODELS_DIR / "insightface"))


class Settings(BaseSettings):
    APP_NAME: str = "SENTINEL AI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development | production
    DEBUG: bool = True

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Database (SQLite by default, PostgreSQL-compatible via DATABASE_URL)
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'sentinel_ai.db').as_posix()}"

    # Security / JWT
    JWT_SECRET_KEY: str = "sentinel-ai-dev-secret-change-in-production-9f8a7c6d5e"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720  # 12 hours
    OTP_EXPIRE_MINUTES: int = 5
    MOCK_OTP_MODE: bool = True

    # Twilio SMS Gateway
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""

    # AI Models
    YOLO_OBJECT_MODEL: str = str(MODELS_DIR / "yolov8n.pt")
    YOLO_POSE_MODEL: str = str(MODELS_DIR / "yolov8n-pose.pt")
    YOLO_WEAPON_MODEL: str = str(MODELS_DIR / "weapon_yolov8n.pt")
    INSIGHTFACE_ROOT: str = str(MODELS_DIR / "insightface")
    INSIGHTFACE_PACK: str = "buffalo_sc"

    # Storage paths
    EVIDENCE_DIR: str = str(STORAGE_DIR / "evidence")
    KNOWN_PERSONS_DIR: str = str(STORAGE_DIR / "known_persons")
    RECORDINGS_DIR: str = str(STORAGE_DIR / "recordings")
    SAMPLES_DIR: str = str(STORAGE_DIR / "samples")

    class Config:
        env_file = str(BACKEND_DIR / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def twilio_configured(self) -> bool:
        return bool(self.TWILIO_ACCOUNT_SID and self.TWILIO_AUTH_TOKEN and self.TWILIO_FROM_NUMBER)


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    for folder in [
        Path(settings.EVIDENCE_DIR),
        Path(settings.KNOWN_PERSONS_DIR),
        Path(settings.RECORDINGS_DIR),
        Path(settings.SAMPLES_DIR),
        MODELS_DIR / "ultralytics_cfg",
        MODELS_DIR / "insightface",
    ]:
        folder.mkdir(parents=True, exist_ok=True)
    return settings
