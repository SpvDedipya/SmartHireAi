"""
HireLens AI – Centralised settings.

All environment variables are validated here via Pydantic BaseSettings.
The single `settings` singleton is imported throughout the codebase –
never read os.environ directly outside this module.
"""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Application ────────────────────────────────────────────────
    APP_NAME: str = "HireLens AI"
    APP_ENV: str = "development"          # development | production | testing
    APP_DEBUG: bool = True
    API_V1_STR: str = "/api/v1"

    # ── Server ─────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── Database ───────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite:///./hirelens.db"

    # ── CORS ───────────────────────────────────────────────────────
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # ── AI Services (Phase 3+) ─────────────────────────────────────
    GEMINI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    FAISS_INDEX_PATH: str = "./data/faiss_index.bin"
    ONTOLOGY_DB_PATH: str = "./data/ontology.db"

    # ── Derived helpers ────────────────────────────────────────────
    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @field_validator("APP_ENV")
    @classmethod
    def validate_env(cls, v: str) -> str:
        allowed = {"development", "production", "testing"}
        if v not in allowed:
            raise ValueError(f"APP_ENV must be one of {allowed}")
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cached singleton – avoids re-reading .env on every call."""
    return Settings()


# Module-level singleton for convenient import
settings: Settings = get_settings()
