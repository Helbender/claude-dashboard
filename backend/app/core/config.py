from pathlib import Path
from typing import Literal, Self

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """The only place that reads environment variables. Everything else imports `settings`."""

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    environment: Literal["development", "production"] = "development"
    secret_key: str = "dev"
    database_url: str = "postgresql+psycopg://app:app@localhost:5432/app"
    # Built SPA served by FastAPI in the Docker image; unset in dev, where Vite serves it
    static_dir: Path | None = None

    @field_validator("database_url")
    @classmethod
    def _use_psycopg_driver(cls, url: str) -> str:
        # Hosts hand out postgres:// URLs; SQLAlchemy needs the driver named
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url

    @model_validator(mode="after")
    def _require_secret_in_production(self) -> Self:
        if self.environment == "production" and self.secret_key == "dev":
            raise ValueError("SECRET_KEY must be set in production")
        return self


settings = Settings()
