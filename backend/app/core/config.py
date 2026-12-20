"""Central application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, computed_field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import URL

# Project root: .../Study Flow/
BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application settings sourced from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", BASE_DIR / "backend" / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "StudyFlow API"
    APP_VERSION: str = "0.1.0"
    APP_DESCRIPTION: str = (
        "AI-powered educational video learning platform backend API."
    )
    ENVIRONMENT: Literal["development", "staging", "production", "testing"] = (
        "development"
    )
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Server
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # API Documentation (Swagger / ReDoc)
    DOCS_URL: str | None = "/docs"
    REDOC_URL: str | None = "/redoc"
    OPENAPI_URL: str | None = "/openapi.json"

    # Logging
    LOG_LEVEL: str = "INFO"

    # CORS (supports comma-separated string or JSON list in .env)
    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["*"]
    )
    CORS_ALLOW_HEADERS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["*"]
    )

    # PostgreSQL Connection Settings (no hardcoded production credentials)
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "studyflow_user"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "studyflow_db"

    # Optional full override (e.g. postgresql+psycopg://user:pass@host:port/db)
    DATABASE_URL_OVERRIDE: str | None = Field(default=None, alias="DATABASE_URL")

    # SQLAlchemy Pool Settings
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_PRE_PING: bool = True
    DB_CONNECT_TIMEOUT: int = 3

    # Authentication & Session Security (never hardcode secrets)
    SESSION_COOKIE_NAME: str = "sf_session"
    CSRF_COOKIE_NAME: str = "sf_csrf"
    CSRF_HEADER_NAME: str = "X-CSRF-Token"
    SESSION_EXPIRE_HOURS: int = 168  # 7 days
    COOKIE_SECURE: bool = False  # Set true in production (HTTPS)
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = 24
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30
    AUTH_DEV_EXPOSE_TOKENS: bool = False  # Never enable in production

    # Rate Limiting (requests per window)
    RATE_LIMIT_LOGIN_MAX: int = 10
    RATE_LIMIT_REGISTER_MAX: int = 5
    RATE_LIMIT_FORGOT_MAX: int = 5
    RATE_LIMIT_RESET_MAX: int = 10
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Frontend Base URL (for verification / reset links logged in dev)
    FRONTEND_BASE_URL: str = "http://127.0.0.1:5500"

    @field_validator("CORS_ORIGINS", "CORS_ALLOW_METHODS", "CORS_ALLOW_HEADERS", mode="before")
    @classmethod
    def parse_string_list(cls, value: object) -> object:
        """Accept either a comma-separated string or a JSON/Python list."""
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                import json

                return json.loads(stripped)
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value

    @field_validator("LOG_LEVEL", mode="before")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        return value.upper()

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        """Return the active SQLAlchemy database URL."""
        if self.DATABASE_URL_OVERRIDE:
            return self.DATABASE_URL_OVERRIDE

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER or None,
            password=self.POSTGRES_PASSWORD or None,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
