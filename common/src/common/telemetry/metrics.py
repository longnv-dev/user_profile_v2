"""Prometheus metrics middleware and utilities."""

import time
from typing import Callable

from fastapi import FastAPI, Request, Response
from prometheus_client import Counter, Histogram, Info, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response as StarletteResponse
from starlette.routing import Mount

# Standard metrics
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

REQUEST_IN_PROGRESS = Counter(
    "http_requests_in_progress",
    "Number of HTTP requests in progress",
    ["method", "endpoint"],
)

# Service info
SERVICE_INFO = Info("service", "Service information")


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Middleware that collects Prometheus metrics for HTTP requests.
    
    Usage:
        app.add_middleware(MetricsMiddleware)
    """
    
    def __init__(self, app: FastAPI, service_name: str = "unknown", version: str = "0.0.0") -> None:
        super().__init__(app)
        SERVICE_INFO.info({
            "name": service_name,
            "version": version,
        })
    
    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        # Skip metrics endpoint
        if request.url.path == "/metrics":
            return await call_next(request)
        
        method = request.method
        endpoint = self._get_endpoint(request)
        
        # Count in-progress requests
        REQUEST_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()
        
        # Measure latency
        start_time = time.perf_counter()
        
        try:
            response = await call_next(request)
            status_code = str(response.status_code)
        except Exception as e:
            status_code = "500"
            raise
        finally:
            # Record metrics
            duration = time.perf_counter() - start_time
            REQUEST_COUNT.labels(
                method=method,
                endpoint=endpoint,
                status_code=status_code,
            ).inc()
            REQUEST_LATENCY.labels(
                method=method,
                endpoint=endpoint,
            ).observe(duration)
        
        return response
    
    @staticmethod
    def _get_endpoint(request: Request) -> str:
        """
        Get the route pattern for the endpoint.
        
        Uses the route path pattern instead of actual path
        to avoid high cardinality from path parameters.
        """
        if request.scope.get("route"):
            route = request.scope["route"]
            return route.path
        return request.url.path


def get_metrics_app() -> FastAPI:
    """
    Create a minimal FastAPI app for serving Prometheus metrics.
    
    This can be mounted on the main app or run separately.
    
    Usage:
        # Mount on main app
        app.mount("/metrics", get_metrics_app())
        
        # Or run on separate port
        uvicorn.run(get_metrics_app(), port=9090)
    """
    metrics_app = FastAPI(openapi_url=None, docs_url=None)
    
    @metrics_app.get("/")
    async def metrics() -> Response:
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST,
        )
    
    return metrics_app


# Business metrics factory
def create_business_counter(name: str, description: str, labels: list[str]) -> Counter:
    """
    Create a business metric counter.
    
    Usage:
        batch_claimed = create_business_counter(
            "batches_claimed_total",
            "Total batches claimed by labelers",
            ["quality_tier", "difficulty"],
        )
        batch_claimed.labels(quality_tier="GOLD", difficulty="MEDIUM").inc()
    """
    return Counter(name, description, labels)


def create_business_histogram(
    name: str,
    description: str,
    labels: list[str],
    buckets: list[float] | None = None,
) -> Histogram:
    """
    Create a business metric histogram.
    
    Usage:
        claim_duration = create_business_histogram(
            "batch_claim_duration_seconds",
            "Time taken to claim a batch",
            ["quality_tier"],
        )
        claim_duration.labels(quality_tier="GOLD").observe(0.5)
    """
    return Histogram(name, description, labels, buckets=buckets)
