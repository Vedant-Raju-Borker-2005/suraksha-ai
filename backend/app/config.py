"""Application configuration loaded from environment variables with safe defaults."""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    app_name: str = "SURAKSHA AI"
    app_version: str = "1.0.0"
    app_env: str = "development"

    # Security
    secret_key: str = "suraksha-ai-dev-secret-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    require_auth_for_admin: bool = False

    # Database
    database_url: str = f"sqlite:///{(BASE_DIR / 'suraksha_ai.db').as_posix()}"

    # AI & Video
    model_path: str = str(BACKEND_DIR / "models" / "yolov8n.onnx")
    confidence_threshold: float = 0.35
    iou_threshold: float = 0.45
    max_upload_mb: int = 100
    target_fps: float = 15.0
    prediction_horizon_sec: float = 2.5

    # Privacy
    privacy_blur_default: bool = False
    raw_retention_hours: int = 24
    retain_raw_uploads: bool = False

    # Optional ESP32 Hardware Bridge
    esp32_enabled: bool = False
    esp32_webhook_url: str = ""
    esp32_timeout_seconds: float = 1.5

    # Directories
    upload_dir: str = str(BASE_DIR / "data" / "uploads")
    processed_dir: str = str(BASE_DIR / "data" / "processed")
    samples_dir: str = str(BASE_DIR / "data" / "samples")

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

# Ensure runtime directories exist
for _d in (settings.upload_dir, settings.processed_dir, settings.samples_dir):
    Path(_d).mkdir(parents=True, exist_ok=True)
