"""Telemetry middleware for request tracing."""

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class TelemetryMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds custom span attributes for distributed tracing.
    
    Works with the auto-instrumented FastAPI spans to add business context.
    
    Usage:
        app.add_middleware(TelemetryMiddleware)
    """
    
    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        span = trace.get_current_span()
        
        # Add request metadata
        if span.is_recording():
            span.set_attribute("http.client_ip", self._get_client_ip(request))
            span.set_attribute("http.user_agent", request.headers.get("user-agent", ""))
            
            # Correlation ID from header
            correlation_id = request.headers.get("x-correlation-id")
            if correlation_id:
                span.set_attribute("correlation_id", correlation_id)
        
        try:
            response = await call_next(request)
            
            # Add response metadata
            if span.is_recording():
                span.set_attribute("http.response_content_length", 
                                   response.headers.get("content-length", 0))
            
            return response
            
        except Exception as e:
            # Record exception
            if span.is_recording():
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
            raise
    
    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """Extract client IP from request, handling proxies."""
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        
        if request.client:
            return request.client.host
        
        return "unknown"
