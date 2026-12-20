"""FastAPI entry point for the StudyFlow backend application."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.database.session import check_database_connection, engine

setup_logging(settings.LOG_LEVEL)
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Run startup and shutdown tasks for the FastAPI application."""
    logger.info(
        "Starting %s v%s in '%s' mode",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
    )
    connected, message = check_database_connection()
    if connected:
        logger.info("PostgreSQL database check passed.")
    else:
        logger.warning(
            "PostgreSQL is not reachable at startup (%s). "
            "Health endpoint /api/v1/health remains available.",
            message,
        )

    yield

    engine.dispose()
    logger.info("Shutting down %s.", settings.APP_NAME)


def create_app() -> FastAPI:
    """Application factory creating a configured FastAPI instance."""
    application = FastAPI(
        title=settings.APP_NAME,
        description=settings.APP_DESCRIPTION,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        docs_url=settings.DOCS_URL,
        redoc_url=settings.REDOC_URL,
        openapi_url=settings.OPENAPI_URL,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @application.get("/", tags=["Root"], summary="API root")
    async def root() -> dict[str, str]:
        return {
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "running",
            "docs": settings.DOCS_URL or "",
            "health": f"{settings.API_V1_PREFIX}/health",
        }

    return application


app = create_app()
