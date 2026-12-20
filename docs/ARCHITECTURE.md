# StudyFlow Architecture Overview

## Layered Backend Design

The backend follows a clean, layered architecture under `backend/app/` so new features can be added incrementally without coupling HTTP transport, business logic, and persistence:

| Layer | Path | Responsibility |
| --- | --- | --- |
| Entry point | `backend/main.py` | Creates the FastAPI app, configures middleware (CORS), lifespan hooks, OpenAPI/Swagger, and mounts routers. |
| API layer | `backend/app/api/` | Versioned HTTP routers and route handlers (`/api/v1/...`). |
| Core | `backend/app/core/` | Central `Settings` configuration (`config.py`) and structured logging (`logging.py`). |
| Database | `backend/app/database/` | SQLAlchemy `Base` (with naming conventions), engine, `SessionLocal`, `get_db()`, and connectivity checks. |
| Models | `backend/app/models/` | SQLAlchemy ORM table definitions. |
| Schemas | `backend/app/schemas/` | Pydantic request/response validation and serialization models. |
| Services | `backend/app/services/` | Domain business logic and orchestration (including future AI workflows). |
| Repositories | `backend/app/repositories/` | Database query and persistence helpers. |
| Migrations | `backend/alembic/` | Alembic database migration scripts wired to `Base.metadata` and `settings.DATABASE_URL`. |

## Frontend Design

The frontend uses vanilla HTML5, CSS3, and JavaScript under `frontend/`, keeping static assets organized under `assets/` (`css/`, `js/`, `images/`) and future multi-page views under `pages/`.

## Configuration & Security

- All environment-specific values live in `.env` (gitignored), with `.env.example` committed as a template.
- No production credentials are hardcoded in Python source files or `alembic.ini`.
- CORS allowed origins are explicitly configured via `CORS_ORIGINS`.
