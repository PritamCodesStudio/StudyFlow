"""Schemas for API health-check endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Basic application liveness response."""

    status: Literal["ok"] = "ok"
    app: str = Field(..., description="Application name.")
    version: str = Field(..., description="Application version.")
    environment: str = Field(..., description="Active deployment environment.")
    timestamp: datetime = Field(..., description="UTC timestamp of the check.")


class DatabaseHealthResponse(BaseModel):
    """Database connectivity status response."""

    status: Literal["connected", "disconnected"]
    database: Literal["postgresql"] = "postgresql"
    message: str
    timestamp: datetime
