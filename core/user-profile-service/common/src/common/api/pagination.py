"""Pagination utilities for list endpoints."""

from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel

T = TypeVar("T")


class PaginationParams(BaseModel):
    """
    Common pagination query parameters.

    Usage:
        @app.get("/items")
        async def list_items(pagination: PaginationParams = Depends()):
            return await service.list(skip=pagination.skip, limit=pagination.limit)
    """

    page: int = Query(1, ge=1, description="Page number (1-indexed)")
    size: int = Query(20, ge=1, le=100, description="Items per page")

    @property
    def skip(self) -> int:
        """Calculate offset for database query."""
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        """Alias for size."""
        return self.size


class PagedResponse(BaseModel, Generic[T]):
    """
    Generic paginated response wrapper.

    Usage:
        return PagedResponse(
            items=batches,
            total=100,
            page=1,
            size=20,
        )
    """

    items: list[T]
    total: int
    page: int
    size: int

    @property
    def pages(self) -> int:
        """Total number of pages."""
        return (self.total + self.size - 1) // self.size if self.size > 0 else 0

    @property
    def has_next(self) -> bool:
        """Check if there is a next page."""
        return self.page < self.pages

    @property
    def has_prev(self) -> bool:
        """Check if there is a previous page."""
        return self.page > 1

    @classmethod
    def create(
        cls,
        items: list[T],
        total: int,
        pagination: PaginationParams,
    ) -> "PagedResponse[T]":
        """Factory method to create from pagination params."""
        return cls(
            items=items,
            total=total,
            page=pagination.page,
            size=pagination.size,
        )
