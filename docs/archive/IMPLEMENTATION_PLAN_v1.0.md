# Assignment Service Implementation Plan

**Version:** 1.1  
**Date:** 2025-12-28  
**Based On:** ARCHITECTURE_DESIGN_v0.2.md  
**Updated:** Incorporated review recommendations

---

## Overview

This document outlines the implementation plan for the Assignment Service following the Clean Architecture pattern. The service will use the `adlp-common` package (v0.3.0+) for shared infrastructure components including OpenTelemetry.

---

## Implementation Phases

### Phase 1: Project Setup & Configuration
- [ ] Create project structure with Poetry
- [ ] Configure pyproject.toml with dependencies (including adlp-common v0.3.0)
- [ ] Create configuration module extending common.config
- [ ] **Setup OpenTelemetry instrumentation (using common.telemetry)**
- [ ] **Setup Prometheus metrics endpoint**
- [ ] Setup Dockerfile and docker-compose for local development
- [ ] Configure Alembic for database migrations

### Phase 2: Domain Layer (Core Business Logic)
- [ ] **Value Objects:**
  - BatchStatus (enum)
  - Priority (calculated value)
  - Money (decimal + currency)
  - QualityTier (enum)
  - **Difficulty (enum: EASY, MEDIUM, HARD)**
  - **Skills (wrapper for skill matching logic)**
  - **UnlockReason (enum: TIMEOUT, MANUAL, SYSTEM)**
- [ ] Entities: Assignment, LabelerProfile
- [ ] Aggregate: Batch (with domain events)
- [ ] **Domain Interfaces (Protocols):**
  - IBatchRepository
  - ILabelerProfileRepository
  - ILockManager
- [ ] Domain Services: RoutingEngine, PriorityCalculator, PricingCalculator
- [ ] **Domain Events:**
  - BatchCreated
  - **BatchRouted** (ADR-002)
  - BatchClaimed
  - BatchLocked
  - BatchUnlocked
  - BatchSubmitted
  - **BatchExpired**
  - **BatchReworked**
  - **ProgressUpdated**

### Phase 3: Infrastructure Layer (Adapters)
- [ ] Database Models (SQLAlchemy)
- [ ] **Database Indexes (per Architecture 3.4):**
  - idx_batches_status
  - idx_batches_priority
  - idx_eligible_labeler
  - idx_eligible_batch
  - idx_outbox_unpublished
- [ ] Repositories implementing domain interfaces:
  - BatchRepository
  - AssignmentRepository
  - LabelerProfileRepository
- [ ] Redis Lock Manager (using common.cache)
- [ ] **Kafka Messaging (infrastructure/messaging/):**
  - Producer wrapper
  - Consumer handlers
- [ ] **Outbox (infrastructure/outbox/):**
  - OutboxRelay setup
- [ ] Unit of Work

### Phase 4: Application Layer (Use Cases)
- [ ] **Commands:**
  - **CreateBatch** (from PrelabelCompleted)
  - ClaimBatch
  - LockBatch
  - UnlockBatch
  - SubmitBatch
  - UpdateProgress
  - **RequeueBatch** (from QualityRejected)
- [ ] **Queries:**
  - GetBatch
  - GetAvailablePool
  - GetLabelerBatches
  - **GetBatchStatistics**
- [ ] **Event Handlers:**
  - PrelabelCompletedHandler
  - LabelerProfileHandler (SkillVerified, RatingUpdated, LabelerCreated)
  - QualityRejectedHandler
  - **LockExpiryHandler** (Redis keyspace notification)

### Phase 5: API Layer (FastAPI)
- [ ] Batch Routes: CRUD + Claim/Lock/Submit
- [ ] Pool Routes: Available batches for labeler
- [ ] Health Routes (using common.api)
- [ ] **Metrics endpoint (/metrics)**
- [ ] Request/Response Schemas
- [ ] **Rate Limiting middleware**

### Phase 6: Entrypoints & Testing
- [ ] API entrypoint (main.py)
- [ ] Kafka Consumer entrypoint
- [ ] Outbox Relay entrypoint
- [ ] **Lock Expiry Safety Net scheduler**
- [ ] Unit Tests
- [ ] Integration Tests

---

## Updated Project Structure

```
core/assignment-service/
├── alembic/
│   ├── versions/
│   └── env.py
├── src/
│   └── assignment/
│       ├── __init__.py
│       ├── config.py
│       ├── container.py
│       ├── exceptions.py
│       │
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── aggregates/
│       │   │   ├── __init__.py
│       │   │   └── batch.py
│       │   ├── entities/
│       │   │   ├── __init__.py
│       │   │   ├── assignment.py
│       │   │   └── labeler_profile.py
│       │   ├── value_objects/
│       │   │   ├── __init__.py
│       │   │   ├── batch_status.py
│       │   │   ├── priority.py
│       │   │   ├── money.py
│       │   │   ├── quality_tier.py
│       │   │   ├── difficulty.py          # NEW
│       │   │   ├── skills.py              # NEW
│       │   │   └── unlock_reason.py       # NEW
│       │   ├── interfaces/                # NEW
│       │   │   ├── __init__.py
│       │   │   ├── batch_repository.py
│       │   │   ├── labeler_profile_repository.py
│       │   │   └── lock_manager.py
│       │   ├── services/
│       │   │   ├── __init__.py
│       │   │   ├── routing_engine.py
│       │   │   ├── priority_calculator.py
│       │   │   └── pricing_calculator.py
│       │   └── events.py
│       │
│       ├── application/
│       │   ├── __init__.py
│       │   ├── commands/
│       │   │   ├── __init__.py
│       │   │   ├── create_batch.py        # NEW
│       │   │   ├── claim_batch.py
│       │   │   ├── lock_batch.py
│       │   │   ├── unlock_batch.py
│       │   │   ├── submit_batch.py
│       │   │   ├── update_progress.py
│       │   │   └── requeue_batch.py       # NEW
│       │   ├── queries/
│       │   │   ├── __init__.py
│       │   │   ├── get_batch.py
│       │   │   ├── get_pool.py
│       │   │   ├── get_labeler_batches.py
│       │   │   └── get_batch_statistics.py  # NEW
│       │   ├── event_handlers/
│       │   │   ├── __init__.py
│       │   │   ├── prelabel_completed_handler.py
│       │   │   ├── labeler_profile_handler.py
│       │   │   ├── quality_rejected_handler.py
│       │   │   └── lock_expiry_handler.py    # NEW
│       │   └── dtos.py
│       │
│       ├── infrastructure/
│       │   ├── __init__.py
│       │   ├── database/
│       │   │   ├── __init__.py
│       │   │   └── models.py
│       │   ├── repositories/
│       │   │   ├── __init__.py
│       │   │   ├── batch_repository.py
│       │   │   ├── assignment_repository.py
│       │   │   └── labeler_profile_repository.py
│       │   ├── messaging/                 # NEW
│       │   │   ├── __init__.py
│       │   │   ├── producer.py
│       │   │   └── consumer.py
│       │   ├── cache/
│       │   │   ├── __init__.py
│       │   │   └── lock_manager.py
│       │   ├── outbox/                    # NEW
│       │   │   ├── __init__.py
│       │   │   └── relay.py
│       │   └── uow.py
│       │
│       ├── api/
│       │   ├── __init__.py
│       │   ├── main.py
│       │   ├── dependencies.py
│       │   └── v1/
│       │       ├── __init__.py
│       │       ├── routes/
│       │       │   ├── __init__.py
│       │       │   ├── batches.py
│       │       │   ├── pool.py
│       │       │   └── health.py
│       │       └── schemas.py
│       │
│       └── entrypoints/
│           ├── __init__.py
│           ├── run_consumer.py
│           ├── run_relay.py
│           └── run_safety_net.py          # NEW
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── conftest.py
│
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── README.md
```

---

## Common Package Integration (v0.3.0)

The service will use `adlp-common` for:
- **Configuration**: BaseSettings, DatabaseSettings, KafkaSettings, RedisSettings
- **Database**: Base, TimestampMixin, UUIDMixin, BaseRepository, UnitOfWork
- **Events**: DomainEvent, KafkaProducer, KafkaConsumer, OutboxProcessor
- **Cache**: RedisClient, DistributedLock, RedisSubscriber
- **Auth**: CurrentUser, get_current_user
- **API**: AppException, PagedResponse, HealthCheckRouter
- **Utils**: IDGenerator (UUIDv7)
- **Telemetry** (NEW):
  - setup_telemetry, TelemetryConfig
  - TelemetryMiddleware
  - MetricsMiddleware, get_metrics_app
- **Logging**: setup_logging, CorrelationIdMiddleware

---

## Database Schema (with Indexes)

```sql
-- Batches table
CREATE TABLE batches (
    id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    source_item_id UUID NOT NULL UNIQUE,
    task_count INTEGER NOT NULL,
    completed_task_count INTEGER NOT NULL DEFAULT 0,
    priority_score INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'QUEUED',
    quality_tier VARCHAR(20) NOT NULL,
    difficulty VARCHAR(20) NOT NULL,
    required_skills TEXT[] NOT NULL,
    estimated_duration_minutes INTEGER NOT NULL,
    earning_amount DECIMAL(10,2) NOT NULL,
    earning_currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    deadline TIMESTAMPTZ,
    rejection_count INTEGER NOT NULL DEFAULT 0,      -- NEW
    rejection_reason TEXT,                            -- NEW
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    version INTEGER NOT NULL DEFAULT 1
);

-- Indexes
CREATE INDEX idx_batches_status ON batches(status);
CREATE INDEX idx_batches_priority ON batches(priority_score DESC) WHERE status = 'QUEUED';
CREATE INDEX idx_batches_skills ON batches USING GIN(required_skills);

-- Assignments table
CREATE TABLE assignments (
    id UUID PRIMARY KEY,
    batch_id UUID NOT NULL REFERENCES batches(id),
    labeler_id UUID NOT NULL,
    claimed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    locked_until TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    earning_amount DECIMAL(10,2),
    unlock_reason VARCHAR(20),                        -- NEW
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(batch_id)
);

-- Labeler Profiles (local cache)
CREATE TABLE labeler_profiles (
    labeler_id UUID PRIMARY KEY,
    verified_skills TEXT[] NOT NULL DEFAULT '{}',
    rating INTEGER NOT NULL DEFAULT 0,
    active_batch_count INTEGER NOT NULL DEFAULT 0,
    max_concurrent_batches INTEGER NOT NULL DEFAULT 3,
    preferred_timezone VARCHAR(50),
    synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Batch Eligible Labelers (pre-routing)
CREATE TABLE batch_eligible_labelers (
    batch_id UUID NOT NULL REFERENCES batches(id),
    labeler_id UUID NOT NULL,
    routed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (batch_id, labeler_id)
);

-- Indexes
CREATE INDEX idx_eligible_labeler ON batch_eligible_labelers(labeler_id);
CREATE INDEX idx_eligible_batch ON batch_eligible_labelers(batch_id);

-- Outbox
CREATE TABLE outbox (
    id UUID PRIMARY KEY,
    aggregate_type VARCHAR(100) NOT NULL,
    aggregate_id UUID NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    topic VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    published_at TIMESTAMPTZ
);

CREATE INDEX idx_outbox_unpublished ON outbox(created_at) WHERE published_at IS NULL;
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /v1/pool | Get available batches for current labeler |
| GET | /v1/batches/{id} | Get batch details |
| POST | /v1/batches/{id}/claim | Claim a batch |
| POST | /v1/batches/{id}/lock | Lock batch (start working) |
| POST | /v1/batches/{id}/unlock | Unlock batch (abandon) |
| POST | /v1/batches/{id}/submit | Submit batch |
| PATCH | /v1/batches/{id}/progress | Update checkpoint |
| GET | /v1/labelers/me/batches | Get current labeler's batches |
| GET | /health | Liveness probe |
| GET | /health/ready | Readiness probe |
| GET | /metrics | Prometheus metrics |

---

## Kafka Topics

| Topic | Direction | Events |
|-------|-----------|--------|
| `prelabeling-events` | Consume | PrelabelCompleted |
| `user-profile-events` | Consume | SkillVerified, RatingUpdated, LabelerCreated |
| `quality-events` | Consume | QualityRejected |
| `assignment-events` | Publish | BatchCreated, BatchRouted, BatchClaimed, BatchLocked, BatchSubmitted, BatchUnlocked, BatchExpired, ProgressUpdated |

---

## Verification Plan

### Unit Tests
- Domain aggregates (Batch state transitions)
- Value objects (Priority calculation, Skills matching)
- Domain services (RoutingEngine, PricingCalculator)

### Integration Tests
- Repository operations with actual database
- Kafka producer/consumer with testcontainers
- Redis lock manager + expiry handling
- Outbox processor

### E2E Tests
- Full claim flow via API
- Lock expiry scenario
- Quality rejection requeue
- Targeted notification flow

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Redis keyspace notification loss | Safety net scheduler every 5 minutes |
| Duplicate Kafka messages | UNIQUE constraint on source_item_id |
| Race condition on claim | Optimistic locking + DB constraint |
| Profile data stale | `synced_at` timestamp + periodic full sync |
| OTLP collector unavailable | Graceful degradation, local fallback logging |
