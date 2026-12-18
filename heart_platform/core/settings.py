from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "local"
    database_url: str = "sqlite:///./data/platform.db"
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_minutes: int = 60
    auto_create_tables: bool = True
    model_path: str = "artifacts/stress_model.joblib"
    model_metadata_path: str = "artifacts/model_metrics.json"
    cors_origins: str = "http://127.0.0.1:8000,http://localhost:8000"

    def check(self):
        if self.environment.lower() != "local":
            if len(self.jwt_secret) < 32:
                raise RuntimeError("JWT_SECRET must be set to a 32+ character random secret")
            if self.auto_create_tables and self.environment.lower() == "production":
                raise RuntimeError("Disable AUTO_CREATE_TABLES in production; use migrations")
        if not self.jwt_secret:
            # Deterministic dev secret is unsafe across deployments; only allow local.
            self.jwt_secret = "development-only-NOT-SECURE-CHANGE-BEFORE-DEPLOYMENT"
        if self.database_url.startswith("sqlite"):
            Path("data").mkdir(exist_ok=True)


@lru_cache

def get_settings() -> Settings:
    settings = Settings()
    settings.check()
    return settings
