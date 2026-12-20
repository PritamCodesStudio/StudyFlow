"""SQLAlchemy engine, sessionmaker, and database health helpers."""

from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("database")

_connect_args: dict[str, Any] = {}
if settings.DATABASE_URL.startswith("postgresql"):
    _connect_args["connect_timeout"] = settings.DB_CONNECT_TIMEOUT

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DB_ECHO,
    pool_pre_ping=settings.DB_POOL_PRE_PING,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a scoped SQLAlchemy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> tuple[bool, str]:
    """Check whether PostgreSQL is reachable without raising unhandled errors.

    Returns:
        A tuple of (is_connected, message).
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "Database connection successful."
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", exc.__class__.__name__)
        return False, "Database is unreachable. Verify PostgreSQL is running and .env settings are correct."
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.error("Unexpected database error: %s", exc.__class__.__name__)
        return False, "Unexpected error while checking database connectivity."
