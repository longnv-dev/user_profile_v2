# ADLP Common Library - Usage Guide

**Version:** 0.3.0  
**Python:** 3.13+  
**Last Updated:** 2025-12-28

---

## Table of Contents

1. [Installation](#1-installation)
2. [Configuration Module](#2-configuration-module)
3. [Database Module](#3-database-module)
4. [Events Module](#4-events-module)
5. [Cache Module](#5-cache-module)
6. [Auth Module](#6-auth-module)
7. [Logging Module](#7-logging-module)
8. [API Module](#8-api-module)
9. [Utils Module](#9-utils-module)
10. [Telemetry Module](#10-telemetry-module)
11. [Best Practices](#11-best-practices)

---

## 1. Installation

### From Git (Development)

```toml
# pyproject.toml
[tool.poetry.dependencies]
adlp-common = { git = "https://github.com/myorg/adlp-common.git", tag = "v0.2.0" }
```

### From Local Path (Monorepo)

```toml
# pyproject.toml
[tool.poetry.dependencies]
adlp-common = { path = "../common", develop = true }
```

### From Wheel (CI/Production)

```bash
pip install dist/adlp_common-0.2.0-py3-none-any.whl
```

---

## 2. Configuration Module

**Location:** `common.config`

Provides base settings classes using Pydantic Settings for type-safe configuration from environment variables.

### 2.1 BaseSettings

```python
from common.config import BaseSettings

class MyServiceSettings(BaseSettings):
    """Custom settings for your service."""
    
    SERVICE_NAME: str = "my-service"
    API_KEY: str  # Required - will fail if not set
    FEATURE_FLAG: bool = False

# Usage
settings = MyServiceSettings()
print(settings.SERVICE_NAME)
print(settings.is_production)  # Property: True if ENV == "production"
```

**Environment Variables:**
```bash
export SERVICE_NAME=my-service
export ENV=production
export DEBUG=false
export LOG_LEVEL=INFO
```

### 2.2 DatabaseSettings

```python
from common.config import DatabaseSettings

db_settings = DatabaseSettings()

# Build connection URLs
print(db_settings.async_url)  # postgresql+asyncpg://user:pass@host:5432/db
print(db_settings.sync_url)   # postgresql://user:pass@host:5432/db (for Alembic)
```

**Environment Variables:**
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_USER=postgres
export DB_PASSWORD=secret
export DB_NAME=mydb
export DB_POOL_SIZE=5
export DB_MAX_OVERFLOW=10
```

### 2.3 KafkaSettings

```python
from common.config import KafkaSettings

kafka_settings = KafkaSettings()
print(kafka_settings.BOOTSTRAP_SERVERS)
print(kafka_settings.CONSUMER_GROUP_ID)
```

**Environment Variables:**
```bash
export KAFKA_BOOTSTRAP_SERVERS=kafka:9092
export KAFKA_CONSUMER_GROUP_ID=my-service-group
export KAFKA_AUTO_OFFSET_RESET=earliest
export KAFKA_MAX_RETRIES_BEFORE_DLQ=3
```

### 2.4 RedisSettings

```python
from common.config import RedisSettings

redis_settings = RedisSettings()
print(redis_settings.url)  # redis://localhost:6379/0
```

**Environment Variables:**
```bash
export REDIS_HOST=localhost
export REDIS_PORT=6379
export REDIS_DB=0
export REDIS_PASSWORD=secret
export REDIS_SSL=false
```

---

## 3. Database Module

**Location:** `common.db`

Provides async SQLAlchemy 2.0+ patterns including Base class, mixins, generic repository, and Unit of Work.

### 3.1 Base Class and Mixins

```python
from common.db import Base, TimestampMixin, UUIDMixin
from common.utils import IDGenerator
from sqlalchemy.orm import Mapped, mapped_column

class Batch(Base, UUIDMixin, TimestampMixin):
    """Example model with UUID primary key and timestamps."""
    
    __tablename__ = "batches"
    
    name: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(default="pending")
    
    def __init__(self, name: str) -> None:
        self.id = IDGenerator.next_uuid()
        self.name = name
```

**TimestampMixin** adds:
- `created_at`: Auto-set on insert (UTC)
- `updated_at`: Auto-updated on changes (UTC)

**UUIDMixin** adds:
- `id`: UUID primary key column

### 3.2 AsyncSessionManager

```python
from common.db import AsyncSessionManager
from common.config import DatabaseSettings

# Initialize
db_settings = DatabaseSettings()
session_manager = AsyncSessionManager(db_settings)

# Use in async context
async def get_user(labeler_id: str):
    async with session_manager.session() as session:
        result = await session.execute(
            select(User).where(User.id == labeler_id)
        )
        return result.scalar_one_or_none()

# With automatic commit/rollback
async def create_user(name: str):
    async with session_manager.transaction() as session:
        user = User(name=name)
        session.add(user)
        # Commits automatically if no exception

# Cleanup on shutdown
await session_manager.close()
```

### 3.3 Generic Repository (BaseRepository)

```python
from common.db import BaseRepository
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

# Define Pydantic schemas
class BatchCreate(BaseModel):
    name: str
    status: str = "pending"

class BatchUpdate(BaseModel):
    name: str | None = None
    status: str | None = None

# Create repository class
class BatchRepository(BaseRepository[Batch, BatchCreate, BatchUpdate]):
    def __init__(self, session: AsyncSession):
        super().__init__(Batch, session)
    
    # Add custom queries
    async def get_by_status(self, status: str) -> list[Batch]:
        result = await self.session.execute(
            select(Batch).where(Batch.status == status)
        )
        return list(result.scalars().all())

# Usage
async def example():
    async with session_manager.session() as session:
        repo = BatchRepository(session)
        
        # Create
        batch = await repo.create(BatchCreate(name="Batch 1"))
        
        # Read
        batch = await repo.get(batch.id)
        batches = await repo.get_multi(skip=0, limit=10)
        
        # Update
        await repo.update(batch, BatchUpdate(status="completed"))
        
        # Delete
        await repo.delete(batch.id)
        
        # Check existence
        exists = await repo.exists(batch.id)
```

### 3.4 Unit of Work Pattern

```python
from common.db import UnitOfWork, AsyncSessionManager

class MyUnitOfWork(UnitOfWork):
    """Custom UoW with your repositories."""
    
    batches: BatchRepository
    assignments: AssignmentRepository
    
    async def _init_repositories(self) -> None:
        self.batches = BatchRepository(self._session)
        self.assignments = AssignmentRepository(self._session)

# Usage
session_manager = AsyncSessionManager(db_settings)

async def process_batch(batch_id: str):
    async with MyUnitOfWork(session_manager) as uow:
        async with uow.transaction():
            batch = await uow.batches.get(batch_id)
            batch.status = "processing"
            await uow.batches.update(batch, {"status": "processing"})
            
            assignment = await uow.assignments.create(
                AssignmentCreate(batch_id=batch_id, labeler_id="...")
            )
            # Commits at end of transaction block
```

---

## 4. Events Module

**Location:** `common.events`

Provides Kafka producer/consumer with automatic serialization, DLQ support, and Outbox pattern.

### 4.1 Domain Events

```python
from common.events import DomainEvent

class BatchCreated(DomainEvent):
    """Event fired when a batch is created."""
    
    batch_id: str
    name: str
    task_count: int

class BatchClaimed(DomainEvent):
    """Event fired when a labeler claims a batch."""
    
    batch_id: str
    labeler_id: str
    claimed_at: str

# Create event
event = BatchCreated(
    batch_id="123",
    name="Batch 1",
    task_count=100,
    correlation_id="req-456",  # Optional: for distributed tracing
)
print(event.event_id)    # Auto-generated UUIDv7
print(event.event_type)  # "BatchCreated" (from class name)
print(event.occurred_at) # UTC timestamp
```

### 4.2 Kafka Producer

```python
from common.events import KafkaProducer
from common.config import KafkaSettings

# Initialize
kafka_settings = KafkaSettings()
producer = KafkaProducer(kafka_settings, source="assignment-service")

# Publish domain event (auto-serialized to JSON)
async def publish_batch_created(batch: Batch):
    event = BatchCreated(
        batch_id=str(batch.id),
        name=batch.name,
        task_count=batch.task_count,
    )
    await producer.publish(
        topic="batch-events",
        event=event,
        key=str(batch.id),  # Partition key for ordering
    )

# Publish raw bytes (for advanced use)
await producer.publish_raw(
    topic="raw-events",
    value=b'{"custom": "data"}',
    key="key123",
)

# Cleanup
producer.close()
```

### 4.3 Kafka Consumer with DLQ

```python
from common.events import KafkaConsumer, MessageContext

# Initialize with producer (for DLQ)
consumer = KafkaConsumer(kafka_settings, producer=producer)

# Register handlers with decorator
@consumer.subscribe("batch-events")
async def handle_batch_event(data: dict, ctx: MessageContext):
    """Handle batch events."""
    event_type = data.get("type")
    
    if event_type == "BatchCreated":
        batch_id = data["data"]["batch_id"]
        print(f"Processing BatchCreated: {batch_id}")
        # Your logic here
    
    # If this raises an exception 3 times, message goes to DLQ

@consumer.subscribe("user-profile-events")
async def handle_profile_event(data: dict, ctx: MessageContext):
    """Handle profile updates."""
    print(f"Received from partition {ctx.partition}, offset {ctx.offset}")
    print(f"Correlation ID: {data.get('correlation_id')}")

# Start consuming (blocking)
await consumer.start()

# Graceful shutdown
consumer.stop()
```

**MessageContext** provides:
- `topic`: Source topic name
- `partition`: Kafka partition number
- `offset`: Message offset
- `key`: Partition key (if set)
- `headers`: Message headers
- `retry_count`: Current retry attempt

### 4.4 Outbox Pattern (OutboxProcessor)

Ensures reliable event publishing with database transactions.

```python
from common.events import OutboxProcessor
from common.db.base import OutboxModel

# Save event to outbox table (in same transaction as business logic)
async def create_batch_with_event(session: AsyncSession, name: str):
    # Create batch
    batch = Batch(name=name)
    session.add(batch)
    
    # Save event to outbox (same transaction)
    outbox_event = OutboxModel(
        id=IDGenerator.next_uuid(),
        aggregate_type="Batch",
        aggregate_id=batch.id,
        event_type="BatchCreated",
        topic="batch-events",
        payload={
            "batch_id": str(batch.id),
            "name": name,
        },
    )
    session.add(outbox_event)
    
    await session.commit()  # Both saved atomically

# Run outbox processor (in separate process/thread)
processor = OutboxProcessor(
    session_factory=session_manager.session_factory,
    producer=producer,
    batch_size=50,
)

# Run loop (blocking)
await processor.run_loop(interval_seconds=5)

# Or process single batch
processed_count = await processor.process_batch()
```

---

## 5. Cache Module

**Location:** `common.cache`

Provides async Redis client, distributed locking, and Pub/Sub subscriber.

### 5.1 Redis Client

```python
from common.cache import RedisClient
from common.config import RedisSettings

# Initialize
redis_settings = RedisSettings()
redis_client = RedisClient(redis_settings)

# Get client instance
async def cache_example():
    redis = await redis_client.get_client()
    
    # Basic operations
    await redis.set("key", "value", ex=3600)  # TTL 1 hour
    value = await redis.get("key")
    
    # Hash operations
    await redis.hset("user:123", mapping={"name": "John", "role": "admin"})
    user = await redis.hgetall("user:123")
    
    # Lists
    await redis.lpush("queue", "item1", "item2")
    item = await redis.rpop("queue")

# Cleanup
await redis_client.close()
```

### 5.2 Distributed Lock

```python
from common.cache import DistributedLock

async def claim_batch(batch_id: str, labeler_id: str):
    redis = await redis_client.get_client()
    
    lock = DistributedLock(
        redis=redis,
        key=f"batch:claim:{batch_id}",
        ttl_seconds=30,
        retry_delay=0.1,
        max_retries=50,
    )
    
    # Option 1: Context manager (auto release)
    async with lock:
        # Critical section - only one worker can be here
        await process_claim(batch_id, labeler_id)
    
    # Option 2: Manual acquire/release
    if await lock.acquire(blocking=True):
        try:
            await process_claim(batch_id, labeler_id)
        finally:
            await lock.release()
    
    # Option 3: Non-blocking try
    if await lock.acquire(blocking=False):
        # Got the lock
        await lock.release()
    else:
        print("Lock is held by another process")
    
    # Extend lock TTL
    await lock.extend(additional_seconds=30)
```

### 5.3 Redis Pub/Sub Subscriber (Keyspace Notifications)

```python
from common.cache import RedisSubscriber

# Initialize
redis = await redis_client.get_client()
subscriber = RedisSubscriber(redis)

# Handle key expiration events
@subscriber.on_expired("batch_lock:*")
async def handle_lock_expired(channel: str, key: str):
    """Called when a batch lock expires (TTL reached)."""
    batch_id = key.split(":")[1]
    print(f"Lock expired for batch: {batch_id}")
    await requeue_batch(batch_id)

# Handle custom channel
@subscriber.on_channel("notifications")
async def handle_notification(channel: str, data: str):
    print(f"Received notification: {data}")

# Start listening (blocking)
await subscriber.start()

# Stop
subscriber.stop()
```

**Prerequisites for Keyspace Notifications:**
```bash
redis-cli CONFIG SET notify-keyspace-events Ex
```

---

## 6. Auth Module

**Location:** `common.auth`

Provides JWT verification with JWKS support and FastAPI integration.

### 6.1 JWT Verification

```python
from common.auth import JwtTokenVerifier, JwtConfig

# Option 1: Using JWKS endpoint (recommended)
config = JwtConfig(
    jwks_url="https://auth.example.com/.well-known/jwks.json",
    algorithms=["RS256"],
    audience="my-api",
    issuer="https://auth.example.com",
    leeway_seconds=30,
)
verifier = JwtTokenVerifier(config)

# Option 2: Using static public key
config = JwtConfig(
    public_key="-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----",
    algorithms=["RS256"],
)
verifier = JwtTokenVerifier(config)

# Verify token
try:
    claims = verifier.verify(token)
    print(claims["sub"])  # User ID
    print(claims["roles"])  # User roles
except jwt.InvalidTokenError as e:
    print(f"Invalid token: {e}")
```

### 6.2 FastAPI Integration

```python
from fastapi import FastAPI, Depends
from common.auth import CurrentUser, create_get_current_user, JwtTokenVerifier, JwtConfig

app = FastAPI()

# Setup verifier
config = JwtConfig(jwks_url="https://auth.example.com/.well-known/jwks.json")
verifier = JwtTokenVerifier(config)
get_current_user = create_get_current_user(verifier)

# Protected route
@app.get("/me")
async def get_me(user: CurrentUser = Depends(get_current_user)):
    return {
        "id": str(user.id),
        "email": user.email,
        "roles": user.roles,
    }

# Check roles/scopes
@app.get("/admin")
async def admin_only(user: CurrentUser = Depends(get_current_user)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    return {"message": "Welcome, admin!"}

# Check specific role
@app.get("/labeler")
async def labeler_only(user: CurrentUser = Depends(get_current_user)):
    if not user.has_role("labeler"):
        raise HTTPException(status_code=403, detail="Labeler role required")
    return {"message": "Hello, labeler!"}
```

### 6.3 Permission Scopes

```python
from common.auth import Scopes, require_scopes

# Available scopes
Scopes.BATCH_READ    # "batch:read"
Scopes.BATCH_CLAIM   # "batch:claim"
Scopes.BATCH_SUBMIT  # "batch:submit"
Scopes.ADMIN         # "admin"

# Check scope
if user.has_scope(Scopes.BATCH_CLAIM):
    await claim_batch(...)
```

---

## 7. Logging Module

**Location:** `common.logging`

Provides structured JSON logging with correlation IDs for distributed tracing.

### 7.1 Setup Logging

```python
from common.logging import setup_logging, get_logger

# Initialize at app startup
setup_logging(
    level="INFO",        # DEBUG, INFO, WARNING, ERROR, CRITICAL
    format="json",       # "json" for production, "console" for development
    service_name="assignment-service",
)

# Get logger instance
logger = get_logger(__name__)

# Log messages
logger.info("Batch created", batch_id="123", task_count=50)
logger.warning("Slow query", duration_ms=1500, query="SELECT ...")
logger.error("Failed to process", error=str(e), batch_id="123")
```

**JSON Output:**
```json
{
  "event": "Batch created",
  "level": "info",
  "timestamp": "2025-12-28T08:30:00.000Z",
  "service": "assignment-service",
  "batch_id": "123",
  "task_count": 50
}
```

### 7.2 Correlation ID Middleware

```python
from fastapi import FastAPI
from common.logging import CorrelationIdMiddleware, setup_logging

app = FastAPI()
app.add_middleware(CorrelationIdMiddleware)

# Setup logging
setup_logging(level="INFO", format="json", service_name="my-service")

@app.get("/")
async def root(request: Request):
    # Access IDs from request state
    print(request.state.correlation_id)  # From X-Correlation-ID header or generated
    print(request.state.request_id)       # Always generated
    
    # IDs are automatically added to all logs in this request context
    logger.info("Processing request")  # Includes correlation_id, request_id
    
    return {"status": "ok"}
```

**Headers:**
- `X-Correlation-ID`: Traced across services (passed through or generated)
- `X-Request-ID`: Unique to this request (always generated)

---

## 8. API Module

**Location:** `common.api`

Provides FastAPI utilities for consistent API behavior.

### 8.1 Exception Handling

```python
from fastapi import FastAPI
from common.api import AppException, NotFoundError, ConflictError, ValidationError
from common.api.exceptions import register_exception_handlers

app = FastAPI()
register_exception_handlers(app)

# Raise custom exceptions
@app.get("/batches/{batch_id}")
async def get_batch(batch_id: str):
    batch = await repo.get(batch_id)
    if not batch:
        raise NotFoundError("Batch", batch_id)
    return batch

@app.post("/batches/{batch_id}/claim")
async def claim_batch(batch_id: str):
    if batch.status != "available":
        raise ConflictError(f"Batch {batch_id} is already claimed")
    # ...

@app.post("/batches")
async def create_batch(data: BatchCreate):
    if data.task_count < 1:
        raise ValidationError("Task count must be at least 1")
    # ...

# Custom exception
class BatchNotAvailableError(AppException):
    def __init__(self, batch_id: str):
        super().__init__(
            status_code=409,
            error="BatchNotAvailable",
            detail=f"Batch {batch_id} is not available for claiming",
        )
```

**Error Response Format:**
```json
{
  "error": "BatchNotFound",
  "code": "BATCH_NOT_FOUND",
  "detail": "Batch with id '123' not found",
  "request_id": "abc-123"
}
```

### 8.2 Pagination

```python
from fastapi import Depends
from common.api import PaginationParams, PagedResponse

@app.get("/batches", response_model=PagedResponse[BatchResponse])
async def list_batches(
    pagination: PaginationParams = Depends(),
    status: str | None = None,
):
    # Use pagination params
    batches = await repo.get_multi(
        skip=pagination.skip,
        limit=pagination.limit,
    )
    total = await repo.count()
    
    return PagedResponse.create(
        items=batches,
        total=total,
        pagination=pagination,
    )
```

**Query Parameters:**
- `?page=1` - Page number (1-indexed)
- `?size=20` - Items per page (max 100)

**Response:**
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "size": 20,
  "pages": 5,
  "has_next": true,
  "has_prev": false
}
```

### 8.3 Health Checks

```python
from fastapi import FastAPI
from common.api import create_health_router

async def check_database() -> bool:
    try:
        async with session_manager.session() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

async def check_redis() -> bool:
    try:
        redis = await redis_client.get_client()
        await redis.ping()
        return True
    except Exception:
        return False

# Create health router with checks
health_router = create_health_router(
    service_name="assignment-service",
    version="1.0.0",
    checks={
        "database": check_database,
        "redis": check_redis,
    },
)

app.include_router(health_router)
```

**Endpoints:**
- `GET /health` - Liveness probe (always returns 200 if app is running)
- `GET /health/ready` - Readiness probe (checks all dependencies)

**Ready Response:**
```json
{
  "status": "healthy",
  "service": "assignment-service",
  "version": "1.0.0",
  "checks": {
    "database": "healthy",
    "redis": "healthy"
  }
}
```

---

## 9. Utils Module

**Location:** `common.utils`

General purpose helper functions.

### 9.1 ID Generator (UUIDv7)

```python
from common.utils import IDGenerator

# Generate UUIDv7 (time-ordered)
new_id = IDGenerator.next_uuid()
print(new_id)  # UUID object

# As string
id_str = IDGenerator.next_uuid_str()
print(id_str)  # "01945678-90ab-7cde-8f01-234567890abc"

# Validate
IDGenerator.is_valid_uuid("01945678-90ab-7cde-8f01-234567890abc")  # True
IDGenerator.is_valid_uuid("invalid")  # False
```

**Why UUIDv7?**
- Time-sorted: Natural ordering by creation time
- Database-friendly: Better B-tree index locality
- Collision-resistant: Includes random bits

### 9.2 DateTime Utilities

```python
from common.utils import utcnow, to_iso_format, from_iso_format

# Get current UTC time (timezone-aware)
now = utcnow()  # datetime.datetime(2025, 12, 28, 8, 30, 0, tzinfo=datetime.timezone.utc)

# Convert to ISO format
iso_str = to_iso_format(now)  # "2025-12-28T08:30:00+00:00"

# Parse from ISO format
dt = from_iso_format("2025-12-28T08:30:00+00:00")
```

---

## 10. Telemetry Module

**Location:** `common.telemetry`

Provides OpenTelemetry distributed tracing and Prometheus metrics for observability.

### 10.1 OpenTelemetry Setup

```python
from common.telemetry import setup_telemetry, TelemetryConfig

# Configure telemetry
config = TelemetryConfig(
    service_name="assignment-service",
    service_version="1.0.0",
    environment="production",
    
    # OTLP collector endpoint
    otlp_endpoint="otel-collector:4317",
    otlp_insecure=True,
    
    # Feature flags
    enable_tracing=True,
    enable_metrics=True,
    enable_auto_instrumentation=True,
)

# Initialize at startup (before creating FastAPI app)
setup_telemetry(config)
```

**Environment Variables:**
```bash
export OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
export OTEL_SERVICE_NAME=assignment-service
```

### 10.2 Instrument FastAPI & SQLAlchemy

```python
from fastapi import FastAPI
from common.telemetry import setup_telemetry, instrument_fastapi, instrument_sqlalchemy
from common.telemetry import TelemetryConfig

# Setup telemetry first
setup_telemetry(TelemetryConfig(service_name="my-service"))

# Create app
app = FastAPI()

# Instrument FastAPI
instrument_fastapi(app)

# Instrument SQLAlchemy (after creating engine)
from common.db import AsyncSessionManager
manager = AsyncSessionManager(db_settings)
instrument_sqlalchemy(manager._engine.sync_engine)
```

### 10.3 Manual Tracing

```python
from common.telemetry import get_tracer

tracer = get_tracer(__name__)

async def claim_batch(batch_id: str, labeler_id: str):
    with tracer.start_as_current_span("claim_batch") as span:
        # Add attributes
        span.set_attribute("batch_id", batch_id)
        span.set_attribute("labeler_id", labeler_id)
        
        # Nested span
        with tracer.start_as_current_span("validate_eligibility"):
            await check_eligibility(labeler_id, batch_id)
        
        with tracer.start_as_current_span("acquire_lock"):
            await lock_batch(batch_id)
        
        span.set_attribute("result", "success")
```

### 10.4 Custom Metrics

```python
from common.telemetry import get_meter

meter = get_meter(__name__)

# Create counter
batches_claimed = meter.create_counter(
    "batches_claimed_total",
    description="Total batches claimed by labelers",
)

# Create histogram
claim_duration = meter.create_histogram(
    "batch_claim_duration_seconds",
    description="Time to claim a batch",
)

# Use in code
batches_claimed.add(1, {"quality_tier": "GOLD", "difficulty": "MEDIUM"})
claim_duration.record(0.5, {"quality_tier": "GOLD"})
```

### 10.5 Telemetry Middleware

```python
from fastapi import FastAPI
from common.telemetry import TelemetryMiddleware

app = FastAPI()

# Add telemetry middleware (adds custom attributes to spans)
app.add_middleware(TelemetryMiddleware)
```

Adds to each request span:
- `http.client_ip`: Client IP (handling X-Forwarded-For)
- `http.user_agent`: User agent string
- `correlation_id`: From X-Correlation-ID header

### 10.6 Prometheus Metrics

```python
from fastapi import FastAPI
from common.telemetry import MetricsMiddleware, get_metrics_app

app = FastAPI()

# Add metrics middleware (collects HTTP metrics)
app.add_middleware(MetricsMiddleware, service_name="my-service", version="1.0.0")

# Mount metrics endpoint
app.mount("/metrics", get_metrics_app())
```

**Available Metrics:**
- `http_requests_total{method, endpoint, status_code}` - Request count
- `http_request_duration_seconds{method, endpoint}` - Request latency histogram
- `http_requests_in_progress{method, endpoint}` - In-progress requests
- `service_info{name, version}` - Service metadata

**Scrape endpoint:** `GET /metrics`

### 10.7 Business Metrics Factory

```python
from common.telemetry.metrics import create_business_counter, create_business_histogram

# Counter
batch_submitted = create_business_counter(
    "batches_submitted_total",
    "Total batches submitted",
    ["quality_tier", "difficulty"],
)
batch_submitted.labels(quality_tier="GOLD", difficulty="HARD").inc()

# Histogram with custom buckets
labeling_time = create_business_histogram(
    "batch_labeling_duration_minutes",
    "Time to complete labeling",
    ["quality_tier"],
    buckets=[5, 15, 30, 60, 120, 240],
)
labeling_time.labels(quality_tier="GOLD").observe(45.5)
```

---

## 11. Best Practices

### 11.1 Project Structure

```
my-service/
├── src/
│   └── myservice/
│       ├── config.py          # Extends common.config.BaseSettings
│       ├── dependencies.py    # DI container
│       ├── domain/            # Domain models
│       ├── application/       # Use cases
│       ├── infrastructure/    # Repositories using common.db
│       └── api/               # Routes using common.api
├── tests/
└── pyproject.toml
```

### 11.2 Configuration Setup

```python
# src/myservice/config.py
from common.config import BaseSettings, DatabaseSettings, KafkaSettings, RedisSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "my-service"
    
    # Nested settings
    db: DatabaseSettings = DatabaseSettings()
    kafka: KafkaSettings = KafkaSettings()
    redis: RedisSettings = RedisSettings()

settings = Settings()
```

### 11.3 Application Startup (with Telemetry)

```python
# src/myservice/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from common.logging import setup_logging, CorrelationIdMiddleware
from common.api.exceptions import register_exception_handlers
from common.telemetry import (
    setup_telemetry, 
    TelemetryConfig, 
    instrument_fastapi,
    TelemetryMiddleware,
    MetricsMiddleware,
    get_metrics_app,
)

# Setup telemetry BEFORE creating app
setup_telemetry(TelemetryConfig(
    service_name=settings.SERVICE_NAME,
    otlp_endpoint=settings.OTLP_ENDPOINT,
))

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging(
        level=settings.LOG_LEVEL,
        format="json" if settings.is_production else "console",
        service_name=settings.SERVICE_NAME,
    )
    await redis_client.get_client()
    
    yield
    
    # Shutdown
    await session_manager.close()
    await redis_client.close()

app = FastAPI(lifespan=lifespan)

# Add middleware stack
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(TelemetryMiddleware)
app.add_middleware(MetricsMiddleware, service_name=settings.SERVICE_NAME, version="1.0.0")
register_exception_handlers(app)

# Instrument FastAPI
instrument_fastapi(app)

# Mount metrics endpoint
app.mount("/metrics", get_metrics_app())
```

### 11.4 Testing with Common Library

```python
# tests/conftest.py
import pytest
from common.db import AsyncSessionManager
from common.config import DatabaseSettings

@pytest.fixture
async def db_session():
    settings = DatabaseSettings(
        HOST="localhost",
        PORT=5432,
        USER="test",
        PASSWORD="test",
        NAME="test_db",
    )
    manager = AsyncSessionManager(settings)
    async with manager.session() as session:
        yield session
    await manager.close()
```

---

## Changelog

### v0.3.0 (2025-12-28)
- Added Telemetry module with OpenTelemetry support
- Added Prometheus metrics middleware
- Auto-instrumentation for FastAPI, SQLAlchemy, Redis, HTTPX
- Added TelemetryMiddleware and MetricsMiddleware
- Added business metrics factory

### v0.2.0 (2025-12-28)
- Upgraded Python target to 3.13
- Updated all dependencies to latest stable versions
- Added comprehensive documentation
- Improved type hints and async patterns

### v0.1.0 (2025-12-28)
- Initial release
- Core modules: config, db, events, cache, auth, logging, api, utils
