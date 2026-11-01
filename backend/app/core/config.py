import os
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "Distress Signal Monitoring (Research Prototype)"
    APP_ENV: str = "development"
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    SYNC_DATABASE_URL: str = "sqlite:///./app.db"

    # Security & Encryption (AES-256 requires 32 bytes = 64 hex characters)
    MASTER_KEY_HEX: str = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    SESSION_SECRET_KEY: str = "change-this-in-production-demo-secret-key-32-chars-minimum"
    SESSION_COOKIE_NAME: str = "session_token"
    COUNSELLOR_COOKIE_NAME: str = "counsellor_token"

    # Seed Counsellor Credentials
    SEED_COUNSELLOR_EMAIL: str = "counsellor@demo.local"
    SEED_COUNSELLOR_PASSWORD: str = "DemoCounsellorPass2026!"

    # Rules and ML Configuration
    RULE_SET_VERSION: str = "rules-0.1.0"
    RESEARCH_MODEL_PATH: str = "ml/models/m2_model.joblib"
    RESEARCH_CLASSIFIER_ENABLED: bool = True

    # Outbox worker
    OUTBOX_POLL_INTERVAL_SECONDS: float = 2.0

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
