"""API module - FastAPI utilities and common patterns."""

from common.api.exceptions import AppException, exception_handler
from common.api.pagination import PagedResponse, PaginationParams
from common.api.health import HealthCheckRouter, create_health_router

__all__ = [
    "AppException",
    "exception_handler",
    "PagedResponse",
    "PaginationParams",
    "HealthCheckRouter",
    "create_health_router",
]
