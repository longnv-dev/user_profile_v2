# Common Library Design Document

**Status:** Approved
**Version:** 0.4
**Date:** 2025-12-28
**Python:** 3.13+
**Scope:** Shared utilities, infrastructure adapters, and base classes for ADLP Microservices.

> **📚 See [USAGE.md](./USAGE.md) for detailed usage documentation with examples.**

---

## 1. Overview
The `common` library serves as a foundational layer for all microservices in the AI Data Labeling Platform (ADLP). Its goal is to reduce code duplication, enforce consistency across services, and standardize infrastructure interactions (Kafka, Redis, Postgres, Logging).

**Key Design Principles:**
- **Async First:** Fully supports Python's `asyncio` for high-performance I/O operations (Database, Redis, Kafka).
- **Type Safety:** Built with Pydantic and strict type hints.
- **Production Ready:** Includes robust error handling, retries (DLQ), and observability.

## 2. Directory Structure
The library will be organized into logical modules, including automation tools like Makefile and Dockerfile.

```
common/
├── src/
│   ├── common/
│   │   ├── __init__.py
│   │   ├── api/                 # FastAPI helpers
│   │   ├── auth/                # JWT & Security (pyjwt)
│   │   ├── config/              # Base Configuration
│   │   ├── db/                  # Database Core (Async SQLAlchemy)
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── session.py
│   │   │   ├── repository.py    # Generic Async Repository
│   │   │   └── uow.py           # Unit of Work
│   │   ├── events/              # Kafka & Messaging
│   │   │   ├── __init__.py
│   │   │   ├── producer.py
│   │   │   ├── consumer.py
│   │   │   └── outbox.py        # Outbox Processor
│   │   ├── cache/               # Redis & Locking
│   │   ├── logging/             # Observability
│   │   ├── utils/               # General Helpers
│   │   └── types/               # Common Types/Enums
├── tests/                       # Unit and Integration Tests
├── Dockerfile.base              # Shared Base Image for Microservices
├── Makefile                     # Build & Test Automation
├── pyproject.toml               # Poetry Configuration
└── README.md
```

## 3. Module Details

### 3.1. Auth (`common.auth`)
Standardizes authentication and authorization across services.
- **Components:**
    - `JwtTokenVerifier`: Async verifier for JWT signatures. Fetches and caches JWKS (JSON Web Key Set) from Identity Server.
    - `JwkClient`: Client to retrieve public keys from a remote JWKS endpoint with in-memory caching.
    - `CurrentUser`: Pydantic model representing the authenticated user context.
    - `get_current_user`: FastAPI dependency for route protection.
    - `Scopes`: Common permission scopes (Enum).
- **Libraries:** `pyjwt`, `cryptography`.

### 3.2. Configuration (`common.config`)
Base configuration management using Pydantic Settings.
- **Components:**
    - `BaseSettings`: Extends `pydantic_settings.BaseSettings`.
    - `DatabaseSettings`: Async PostgreSQL DSN construction.
    - `KafkaSettings`: Bootstrap servers, Schema Registry URL.
    - `RedisSettings`: Host, Port, DB index, Pool settings.

### 3.3. Database (`common.db`)
SQLAlchemy 2.0+ core setup with **Async** support.
- **Components:**
    - `Base`: Declarative base for SQLAlchemy models.
    - `TimestampMixin`: Adds `created_at` and `updated_at` (UTC).
    - `UUIDMixin`: Adds standard UUID primary key.
    - `AsyncSessionManager`: Dependency for providing `AsyncSession`.
    - `BaseRepository[Model, CreateSchema, UpdateSchema]`: Generic Async Repository implementing common CRUD (get, create, update, delete, list).
    - `UnitOfWork`: Context manager for transactional integrity.
    - `OutboxModel`: Standard definitions for the Transactional Outbox table.

### 3.4. Events (`common.events`)
Kafka integration abstractions and Transactional Outbox support.
- **Components:**
    - `EventEnvelope`: Standard JSON structure.
    - `KafkaProducer`: Auto-serializes Pydantic models to JSON bytes.
    - `KafkaConsumer`: Supports DLQ for failed messages.
    - `OutboxProcessor`: Utility that uses `FOR UPDATE SKIP LOCKED` to poll/publish events safely in parallel.

### 3.5. Cache & Locking (`common.cache`)
Redis interactions for caching and distributed locking.
- **Components:**
    - `RedisClient`: Factory to get `redis.asyncio.Redis` instance.
    - `VerifiedRedisLock`: Distributed lock implementation (Redlock compatible).
    - `RedisSubscriber`: Helper to subscribe to Redis Keyspace Notifications (e.g., for lock expiry monitoring).

### 3.6. Logging & Observability (`common.logging`)
Structured logging setup.
- **Components:**
    - `setup_logging()`: Configures `structlog` for JSON output.
    - `CorrelationIdMiddleware`: Injects Request ID into log context.

### 3.7. API (`common.api`)
FastAPI utilities for consistent API behavior.
- **Components:**
    - `PagedResponse[T]`: Generic model for paginated lists.
    - `AppException`: Base exception class.
    - `exception_handler`: Global exception handler.
    - `HealthCheckRouter`: Standard `/health` endpoints.

### 3.8. Utils (`common.utils`)
General purpose helper functions.
- **Components:**
    - `IDGenerator`: Wrapper around `uuid6` to generate **UUIDv7**.

## 4. Automation & Tooling

### 4.1. Dependency Management
We use **Poetry** for dependency resolution and packaging.
- `pyproject.toml` defines all dependencies.
- `poetry.lock` ensures reproducible builds.

### 4.2. Makefile
A `Makefile` will be provided to simplify common tasks:
- `make test`: Run unit tests.
- `make lint`: Run linters (ruff, mypy).
- `make build`: Build the distributable `.whl` package.
- `make docker-base`: Build the `Dockerfile.base` image.

### 4.3. Base Docker Image
A `Dockerfile.base` will be created to serve as the parent image for all microservices. 
- **Benefits:** Pre-installs heavy system dependencies (librdkafka, gcc) and common python packages, speeding up service builds.
- **Content:** 
  - Python 3.11-slim
  - System Dependencies: `curl`, `gcc`, `librdkafka-dev` (for confluent-kafka).
  - Pre-installed `common` library (optional, or installed via pip in child images).

## 5. Distribution Strategy
Dependencies can be resolved in two ways:

1.  **Git Dependency (Development):**
    ```toml
    adlp-common = { git = "https://github.com/myorg/adlp-common.git", tag = "v0.3.0" }
    ```

2.  **Local Wheel / Private Repo (Production/CI):**
    For local development or CI pipelines, we build a wheel file:
    ```bash
    poetry build  # Output: dist/adlp_common-0.3.0-py3-none-any.whl
    ```
    Other services can install directly from this wheel or a private PyPI.

## 6. Usage Example

```python
# In a microservice (e.g., Assignment Service)

from common.db import BaseRepository, UnitOfWork
from common.utils import IDGenerator

# 1. Using Generic Repository
class BatchRepository(BaseRepository[Batch, BatchCreate, BatchUpdate]):
    pass

# 2. generating UUIDv7
new_id = IDGenerator.next_uuid()
```
