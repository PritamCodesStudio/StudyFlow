"""Reusable pagination parameters and response envelope."""

import math
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Query pagination parameters with safe bounds."""

    page: int = Field(default=1, ge=1, description="1-based page index.")
    page_size: int = Field(
        default=20, ge=1, le=100, description="Maximum items per page."
    )

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Consistent paginated list response."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def create(
        cls, items: list[T], *, total: int, params: PaginationParams
    ) -> "PaginatedResponse[T]":
        total_pages = math.ceil(total / params.page_size) if total > 0 else 0
        return cls(
            items=items,
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
        )
