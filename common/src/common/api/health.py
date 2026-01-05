"""Health check endpoints for Kubernetes probes."""

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, Response, status
from pydantic import BaseModel


class HealthStatus(BaseModel):
    """Health check response."""

    status: str
    service: str
    version: str
    checks: dict[str, str] = {}


HealthCheck = Callable[[], Awaitable[bool]]


class HealthCheckRouter:
    """
    Factory for creating health check routers.

    Supports:
    - /health (liveness probe)
    - /health/ready (readiness probe with dependency checks)

    Usage:
        health = HealthCheckRouter("assignment-service", "1.0.0")
        health.add_check("database", db_health_check)
        health.add_check("redis", redis_health_check)
        app.include_router(health.router)
    """

    def __init__(self, service_name: str, version: str) -> None:
        self._service_name = service_name
        self._version = version
        self._checks: dict[str, HealthCheck] = {}
        self._router = APIRouter(tags=["health"])
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Setup health check routes."""

        @self._router.get("/health", response_model=HealthStatus)
        async def liveness() -> HealthStatus:
            """Liveness probe - always returns healthy if app is running."""
            return HealthStatus(
                status="healthy",
                service=self._service_name,
                version=self._version,
            )

        @self._router.get("/health/ready")
        async def readiness(response: Response) -> HealthStatus:
            """Readiness probe - checks all dependencies."""
            checks: dict[str, str] = {}
            all_healthy = True

            for name, check in self._checks.items():
                try:
                    is_healthy = await check()
                    checks[name] = "healthy" if is_healthy else "unhealthy"
                    if not is_healthy:
                        all_healthy = False
                except Exception as e:
                    checks[name] = f"error: {e}"
                    all_healthy = False

            if not all_healthy:
                response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

            return HealthStatus(
                status="healthy" if all_healthy else "unhealthy",
                service=self._service_name,
                version=self._version,
                checks=checks,
            )

    def add_check(self, name: str, check: HealthCheck) -> None:
        """Add a health check for readiness probe."""
        self._checks[name] = check

    @property
    def router(self) -> APIRouter:
        """Get the FastAPI router."""
        return self._router


def create_health_router(
    service_name: str,
    version: str,
    checks: dict[str, HealthCheck] | None = None,
) -> APIRouter:
    """
    Convenience function to create a health router.

    Args:
        service_name: Name of the service.
        version: Service version.
        checks: Dictionary of health checks.

    Returns:
        Configured APIRouter.
    """
    health = HealthCheckRouter(service_name, version)
    if checks:
        for name, check in checks.items():
            health.add_check(name, check)
    return health.router
