from pathlib import Path
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator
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

    # Host and Origin headers accepted: stops other sites (DNS rebinding, cross-site WebSockets)
    allowed_hosts: list[str] = ["localhost", "127.0.0.1"]
    allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5000",
        "http://127.0.0.1:5000",
    ]
    # Claude Code's own variable for a non-default ~/.claude
    claude_config_dir: Path = Path.home() / ".claude"
    # Command the terminal runs, and the only folders it may run in
    claude_command: str = "claude"
    terminal_dirs: list[Path] = [ROOT]
    # Header curl sends with every hook event; created on first use
    hook_header_file: Path = Path.home() / ".claude-dashboard" / "hook-header"
    # Sessions with no events for this long are deleted
    retention_days: int = Field(default=30, ge=1)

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
