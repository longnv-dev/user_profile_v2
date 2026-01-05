"""OpenTelemetry setup and configuration."""

import logging
from typing import Any

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class TelemetryConfig(BaseModel):
    """OpenTelemetry configuration."""
    
    service_name: str
    service_version: str = "1.0.0"
    environment: str = "development"
    
    # OTLP Exporter settings
    otlp_endpoint: str | None = None
    otlp_insecure: bool = True
    
    # Feature flags
    enable_tracing: bool = True
    enable_metrics: bool = True
    enable_auto_instrumentation: bool = True
    
    # Sampling
    trace_sample_rate: float = 1.0  # 1.0 = sample all


def setup_telemetry(config: TelemetryConfig) -> None:
    """
    Initialize OpenTelemetry with tracing and metrics.
    
    Call this at application startup before creating FastAPI app.
    
    Usage:
        config = TelemetryConfig(
            service_name="assignment-service",
            otlp_endpoint="otel-collector:4317",
        )
        setup_telemetry(config)
    """
    # Create resource with service info
    resource = Resource.create({
        "service.name": config.service_name,
        "service.version": config.service_version,
        "deployment.environment": config.environment,
    })
    
    # Setup tracing
    if config.enable_tracing:
        _setup_tracing(resource, config)
        logger.info(f"Tracing enabled for {config.service_name}")
    
    # Setup metrics
    if config.enable_metrics:
        _setup_metrics(resource, config)
        logger.info(f"Metrics enabled for {config.service_name}")
    
    # Auto-instrument common libraries
    if config.enable_auto_instrumentation:
        _setup_auto_instrumentation()
        logger.info("Auto-instrumentation enabled")


def _setup_tracing(resource: Resource, config: TelemetryConfig) -> None:
    """Setup OpenTelemetry tracing."""
    tracer_provider = TracerProvider(resource=resource)
    
    if config.otlp_endpoint:
        # Export to OTLP collector
        exporter = OTLPSpanExporter(
            endpoint=config.otlp_endpoint,
            insecure=config.otlp_insecure,
        )
        processor = BatchSpanProcessor(exporter)
        tracer_provider.add_span_processor(processor)
    
    trace.set_tracer_provider(tracer_provider)


def _setup_metrics(resource: Resource, config: TelemetryConfig) -> None:
    """Setup OpenTelemetry metrics."""
    readers = []
    
    if config.otlp_endpoint:
        # Export to OTLP collector
        exporter = OTLPMetricExporter(
            endpoint=config.otlp_endpoint,
            insecure=config.otlp_insecure,
        )
        reader = PeriodicExportingMetricReader(exporter, export_interval_millis=60000)
        readers.append(reader)
    
    meter_provider = MeterProvider(resource=resource, metric_readers=readers)
    metrics.set_meter_provider(meter_provider)


def _setup_auto_instrumentation() -> None:
    """Auto-instrument common libraries."""
    # Redis instrumentation
    RedisInstrumentor().instrument()
    
    # HTTPX client instrumentation
    HTTPXClientInstrumentor().instrument()
    
    # Note: FastAPI and SQLAlchemy need app/engine references
    # They should be instrumented after app creation


def instrument_fastapi(app: Any) -> None:
    """
    Instrument FastAPI application.
    
    Call after creating FastAPI app.
    
    Usage:
        app = FastAPI()
        instrument_fastapi(app)
    """
    FastAPIInstrumentor.instrument_app(app)


def instrument_sqlalchemy(engine: Any) -> None:
    """
    Instrument SQLAlchemy engine.
    
    Call after creating engine.
    
    Usage:
        engine = create_async_engine(...)
        instrument_sqlalchemy(engine.sync_engine)
    """
    SQLAlchemyInstrumentor().instrument(engine=engine)


def get_tracer(name: str) -> trace.Tracer:
    """
    Get a tracer instance for manual instrumentation.
    
    Usage:
        tracer = get_tracer(__name__)
        with tracer.start_as_current_span("my_operation") as span:
            span.set_attribute("batch_id", batch_id)
            ...
    """
    return trace.get_tracer(name)


def get_meter(name: str) -> metrics.Meter:
    """
    Get a meter instance for custom metrics.
    
    Usage:
        meter = get_meter(__name__)
        counter = meter.create_counter("batches_claimed_total")
        counter.add(1, {"quality_tier": "GOLD"})
    """
    return metrics.get_meter(name)
