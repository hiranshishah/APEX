"""
APEX Configuration
==================
All settings are loaded from environment variables.
No secrets are ever hardcoded here.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from .env file or environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # ── Gemini AI (free via Google AI Studio) ──────────────────
    gemini_api_key: str
    gemini_model: str = "gemini-2.5-flash-preview-04-17"
    gemini_embedding_model: str = "text-embedding-004"

    # ── Google Cloud ────────────────────────────────────────────
    google_project_id: str
    google_service_account_path: str = ""   # path to service-account JSON

    # ── Google OAuth (Calendar, Gmail, Tasks) ──────────────────
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str = "http://localhost:8000/auth/google/callback"

    # ── Firebase / Firestore (Spark plan — free) ───────────────
    firebase_credentials_path: str = ""     # path to firebase service account JSON

    # ── App Security ────────────────────────────────────────────
    secret_key: str                         # used to sign session tokens
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ── CORS ────────────────────────────────────────────────────
    allowed_origins: list[str] = ["http://localhost:3000", "https://apex-492506.web.app"]

    # ── App Behaviour ───────────────────────────────────────────
    debug: bool = False
    simulation_cron_day: str = "sun"        # day SimWeek runs automatically
    simulation_cron_hour: int = 22          # 10 PM
    monitor_interval_minutes: int = 15      # how often ProactiveMonitor checks

    # ── External Free APIs ──────────────────────────────────────
    open_meteo_base_url: str = "https://api.open-meteo.com/v1"
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    osrm_base_url: str = "https://router.project-osrm.org"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance (loaded once at startup)."""
    return Settings()
