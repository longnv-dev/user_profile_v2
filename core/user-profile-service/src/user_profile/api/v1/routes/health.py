"""Health check routes."""

from fastapi import APIRouter, Response

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """Basic health check."""
    return {"status": "healthy", "service": "assignment-service"}


@router.get("/health/ready")
async def readiness_check() -> dict:
    """Readiness check (verify dependencies).

    TODO: Add actual checks for:
    - Database connectivity
    - Redis connectivity
    - Kafka connectivity
    """
    # Placeholder - add real checks
    return {"status": "ready"}


@router.get("/health/live")
async def liveness_check() -> dict:
    """Liveness check (is process running)."""
    return {"status": "alive"}


@router.get("/metrics")
async def metrics() -> Response:
    """Prometheus metrics endpoint.

    TODO: Implement with prometheus_client.
    """
    # Placeholder
    return Response(
        content="# HELP\n# TYPE\n",
        media_type="text/plain; charset=utf-8",
    )
