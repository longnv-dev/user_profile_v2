"""Telemetry module - OpenTelemetry instrumentation and Prometheus metrics."""

from common.telemetry.setup import (
    setup_telemetry,
    get_tracer,
    get_meter,
    instrument_fastapi,
    instrument_sqlalchemy,
    TelemetryConfig,
)
from common.telemetry.middleware import TelemetryMiddleware
from common.telemetry.metrics import MetricsMiddleware, get_metrics_app

__all__ = [
    "setup_telemetry",
    "get_tracer",
    "get_meter",
    "instrument_fastapi",
    "instrument_sqlalchemy",
    "TelemetryConfig",
    "TelemetryMiddleware",
    "MetricsMiddleware",
    "get_metrics_app",
]
