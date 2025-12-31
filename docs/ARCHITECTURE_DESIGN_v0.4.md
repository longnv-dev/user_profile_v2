# Architecture Design Document: Assignment Service

**Document ID:** ADLP-ARCH-ASD-v0.4  
**Version:** 0.4  
**Date:** 28 December 2025  
**Status:** Approved  
**Author:** Architecture Team  
**Bounded Context:** Task Assignment (Core Domain)  
**Compliance:** ISO/IEC/IEEE 42010:2011, C4 Model, 4+1 Architectural View Model

---

## Document Control

| Role | Name | Signature | Date |
|------|------|-----------|------|
| **Author** | Architecture Team | | 2025-12-28 |
| **Reviewer** | Tech Lead | | |
| **Approver** | CTO | | |

**Change History:**

| Version | Date | Author | Description |
|---------|------|--------|-------------|
| 0.1 | 2025-12-21 | Architecture Team | Initial tactical design |
| 0.2 | 2025-12-28 | Architecture Team | Major revision based on plan_review_1.md critique |
| 0.3 | 2025-12-28 | Architecture Team | Updated for Implementation Plan v1.3 (Gotchas, Index Optimization) |
| 0.4 | 2025-12-28 | Architecture Team | Alignment with TaskAssignmentDetails v1.3 and Event Catalog v0.3 |

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [C4 Model: Architectural Views](#2-c4-model-architectural-views)
3. [4+1 Architectural Views](#3-41-architectural-views)
4. [Architecture Decision Records (ADRs)](#4-architecture-decision-records-adrs)
5. [Event Flow Specifications](#5-event-flow-specifications)
6. [Integration Patterns](#6-integration-patterns)
7. [Non-Functional Requirements](#7-non-functional-requirements)
8. [Compliance Matrix](#8-compliance-matrix)

---

## 1. Introduction

### 1.1 Purpose

This document provides the **complete architectural design** for the Assignment Service within the AI Data Labeling Platform (ADLP). It follows industry standards including:

- **C4 Model** for hierarchical architectural views
- **4+1 Architectural View Model** for stakeholder perspectives
- **ISO/IEC/IEEE 42010:2011** for architecture description compliance

### 1.2 Scope

| In Scope | Out of Scope |
|----------|--------------|
| Assignment Service architecture | Other bounded contexts |
| Integration patterns with adjacent services | UI/UX design |
| Event flows and contracts | Database implementation details |
| Architecture decisions | Deployment automation scripts |

### 1.3 Stakeholders

| Stakeholder | Concerns | Views |
|-------------|----------|-------|
| **Developers** | Code structure, APIs | Component, Code |
| **Architects** | Integration, patterns | Context, Container |
| **Operations** | Deployment, scaling | Physical |
| **Product Owners** | Business flows | Scenarios |
| **Security** | Data protection, access | All views |

### 1.4 Definitions

| Term | Definition |
|------|------------|
| **Batch** | A group of tasks (segments) assigned to a single labeler |
| **Pool** | Queue of available batches that a labeler is eligible for (pre-routed) |
| **Routing** | Process of matching batch requirements to eligible labelers at creation time |
| **Claim** | Action of labeler taking ownership of a batch from the pool |
| **Assignment** | Persistent ownership record of batch by labeler (stored in PostgreSQL) |
| **Lock** | Temporary exclusive session hold during active labeling (stored in Redis with TTL) |
| **Checkpoint** | Progress state saved during partial completion |
| **Rework** | Batch returned to pool after quality rejection, may require partial or full redo |

---

## 2. C4 Model: Architectural Views

### 2.1 Level 1: System Context Diagram

```plantuml
@startuml System_Context_Diagram
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml

title System Context Diagram - Assignment Service

LAYOUT_TOP_DOWN()
LAYOUT_WITH_LEGEND()

' ===== Layer 1: Actors (Top) =====
Person(labeler, "Labeler", "Person who labels data")
Person(admin, "Admin", "Platform administrator")

' ===== Layer 2: Core System (Middle) =====
System(assignment, "Assignment Service", "Manages batch creation, pool-based claiming, and lock management")

' ===== Layer 3: External Services (Bottom) =====
' Ordered: Inbound (left) -> Central -> Outbound (right)
System_Ext(prelabeling, "Prelabeling Service", "AI prelabeling")
System_Ext(userProfile, "User Profile Service", "Skills & ratings")
System_Ext(qualityAssurance, "Quality Assurance Service", "Quality review, human review, metrics")
System_Ext(labeling, "Labeling Service", "Labeling UI")
System_Ext(notification, "Notification Service", "Push/email")
System_Ext(wallet, "Wallet Service", "Payments")

' ===== Relationships =====
' Actors -> Assignment Service
Rel_D(labeler, assignment, "Claims batches", "HTTPS")
Rel_D(admin, assignment, "Monitors", "HTTPS")

' Inbound events (from external services)
Rel_U(prelabeling, assignment, "PrelabelCompleted", "Kafka")
Rel_U(userProfile, assignment, "LabelerProfile", "Kafka")
Rel_U(qualityAssurance, assignment, "QualityRejected", "Kafka")

' Outbound events (to external services)
Rel_D(assignment, labeling, "BatchClaimed", "Kafka")
Rel_D(assignment, notification, "BatchRouted", "Kafka")
Rel_D(assignment, qualityAssurance, "BatchSubmitted", "Kafka")

' QA Service -> Wallet (outside Assignment Service scope, shown for context)
Rel_D(qualityAssurance, wallet, "QualityApproved", "Kafka")

@enduml
```

**Context Description:**

The Assignment Service is a **Core Domain** service responsible for:
- Creating batches from prelabeled segments
- Managing a pool-based claiming system
- Handling lock/unlock with automatic expiry
- Publishing events for downstream consumers

**Key Integration Patterns:**
- **Event-driven** (async): All external integrations
- **No synchronous REST calls** to other services (autonomous)

---

### 2.2 Level 2: Container Diagram

```plantuml
@startuml Container_Diagram
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml

title Container Diagram - Assignment Service

' LAYOUT_TOP_DOWN()
LAYOUT_WITH_LEGEND()

Container_Boundary(assignment_service, "Assignment Service") {
    Container(api, "FastAPI Application", "Python 3.11", "REST API endpoints for batch operations")
    Container(consumer, "Kafka Consumer", "Python", "Processes incoming events")
    Container(outbox_relay, "Outbox Relay", "Python", "Publishes events from outbox table")
    Container(scheduler, "Scheduler", "APScheduler", "Safety net for lock expiry")
    
    ContainerDb(db, "PostgreSQL", "PostgreSQL 18", "Batches, assignments, labeler profiles, outbox")
    ContainerDb(cache, "Redis", "Redis 8", "Lock management, keyspace notifications")
}

System_Ext(kafka, "Kafka", "Apache Kafka 4.0", "Event streaming")

' Relationships
Rel(api, db, "Reads/Writes", "SQLAlchemy")
Rel(api, cache, "Lock operations", "Redis client")
Rel(consumer, db, "Writes", "SQLAlchemy")
Rel(outbox_relay, db, "Reads outbox", "Polling")
Rel_R(outbox_relay, kafka, "Publishes events")
Rel_L(consumer, kafka, "Consumes events")
Rel(scheduler, db, "Checks expired locks")
Rel_U(cache, api, "Keyspace notifications", "Pub/Sub")

@enduml
```

**Container Responsibilities:**

| Container | Responsibility | Technology |
|-----------|----------------|------------|
| **FastAPI Application** | REST API, business logic | Python 3.11, FastAPI |
| **Kafka Consumer** | Event handlers for external events | confluent-kafka |
| **Outbox Relay** | Transactional outbox pattern implementation | Polling + Kafka |
| **Scheduler** | Safety net for lock expiry | APScheduler |
| **PostgreSQL** | Persistent storage | PostgreSQL 18 |
| **Redis** | Lock management, TTL-based expiry | Redis 8 |

---

### 2.3 Level 3: Component Diagram

```plantuml
@startuml Component_Diagram
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Component.puml

title Component Diagram - Assignment Service

LAYOUT_WITH_LEGEND()

Container_Boundary(api_layer, "API Layer") {
    Component(batch_routes, "Batch Routes", "FastAPI Router", "CRUD operations on batches")
    Component(pool_routes, "Pool Routes", "FastAPI Router", "Pool queries for labelers")
    Component(health_routes, "Health Routes", "FastAPI Router", "Health checks")
}

Container_Boundary(application_layer, "Application Layer") {
    Component(claim_handler, "ClaimBatchHandler", "Command Handler", "Handles batch claiming")
    Component(lock_handler, "LockBatchHandler", "Command Handler", "Handles lock operations")
    Component(profile_sync, "LabelerProfileSync", "Event Handler", "Syncs labeler profiles from events")
    Component(batch_creator, "BatchCreator", "Event Handler", "Creates batches from PrelabelCompleted")
}

Container_Boundary(domain_layer, "Domain Layer") {
    Component(batch_aggregate, "Batch Aggregate", "DDD Aggregate", "Core business logic")
    Component(labeler_profile, "LabelerProfile Entity", "DDD Entity", "Local labeler cache")
    Component(routing_engine, "RoutingEngine", "Domain Service", "Pool filtering logic")
    Component(priority_calc, "PriorityCalculator", "Domain Service", "Priority scoring")
    Component(pricing_calc, "PricingCalculator", "Domain Service", "Earning calculation")
}

Container_Boundary(infrastructure_layer, "Infrastructure Layer") {
    Component(batch_repo, "BatchRepository", "Repository", "Batch persistence")
    Component(profile_repo, "LabelerProfileRepository", "Repository", "Profile persistence")
    Component(redis_lock, "RedisLockManager", "Infrastructure", "Redis-based locks")
    Component(outbox, "OutboxStore", "Infrastructure", "Event outbox")
}

' Relationships
Rel(batch_routes, claim_handler, "Uses")
Rel(pool_routes, routing_engine, "Uses")

Rel(claim_handler, batch_aggregate, "Operates on")
Rel(claim_handler, batch_repo, "Persists via")
Rel(lock_handler, redis_lock, "Manages locks via")

Rel(profile_sync, labeler_profile, "Updates")
Rel(routing_engine, labeler_profile, "Queries")

Rel(batch_creator, batch_aggregate, "Creates")
Rel(batch_aggregate, outbox, "Publishes events to")

@enduml
```

---

### 2.4 Level 4: Code Diagram (Batch Aggregate)

```mermaid
classDiagram
    class Batch {
        -BatchId _id
        -str _name
        -UUID _source_item_id
        -int _task_count
        -int _completed_task_count
        -QualityTier _quality_tier
        -Difficulty _difficulty
        -list~str~ _required_skills
        -BatchStatus _status
        -Priority _priority
        -list~DomainEvent~ _events
        +calculate_priority() Priority
        +claim(labeler_id: UserId) void
        +lock(duration_hours: int) datetime
        +update_progress(completed_count: int) void
        +unlock(reason: UnlockReason) void
        +submit() void
        +progress_percentage() float
    }

    class BatchStatus {
        <<enumeration>>
        QUEUED
        CLAIMED
        LOCKED
        SUBMITTED
        EXPIRED
    }

    class Priority {
        <<value object>>
        -int score
        -int tier_weight
        -int deadline_urgency
        -int difficulty_weight
        +calculate() int
    }

    class Assignment {
        -UUID id
        -UserId labeler_id
        -datetime claimed_at
        -datetime locked_until
        -Money earning_amount
    }

    class LabelerProfile {
        -UserId labeler_id
        -list~str~ verified_skills
        -int rating
        -int active_batch_count
        -int max_concurrent_batches
        +can_work_on(required_skills, min_rating) bool
        +update_from_event(event) void
    }

    Batch --> BatchStatus
    Batch --> Priority
    Batch --> Assignment
    Batch ..> LabelerProfile : "routing uses"
```

---

## 3. 4+1 Architectural Views

### 3.1 Logical View (Structure)

> [!NOTE]
> **Component Structure:** See [Section 2.3 Level 3: Component Diagram](#23-level-3-component-diagram) for the complete component breakdown following C4 Model standards. This section focuses on the **Domain Model** to complement the static structure.

#### 3.1.1 Domain Model (Entity Relationship)

```plantuml
@startuml Domain_Model_ERD
!define primary_key(x) <b><u>x</u></b>
!define not_null(x) <b>x</b>
skinparam linetype ortho

entity "Batch" as batch {
    primary_key(id) : UUID
    not_null(name) : VARCHAR(255)
    not_null(source_item_id) : UUID <<unique>>
    not_null(task_count) : INTEGER
    completed_task_count : INTEGER
    not_null(status) : ENUM
    not_null(quality_tier) : ENUM
    not_null(difficulty) : ENUM
    required_skills : TEXT[]
    priority_score : INTEGER
    earning_amount : DECIMAL
    earning_currency : CHAR(3)
    created_at : TIMESTAMP
    updated_at : TIMESTAMP
}

entity "Assignment" as assignment {
    primary_key(id) : UUID
    not_null(batch_id) : UUID <<fk>>
    not_null(labeler_id) : UUID
    claimed_at : TIMESTAMP
    locked_until : TIMESTAMP
    submitted_at : TIMESTAMP
}

entity "LabelerProfile" as profile {
    primary_key(labeler_id) : UUID
    verified_skills : TEXT[]
    rating : INTEGER
    active_batch_count : INTEGER
    max_concurrent_batches : INTEGER
    synced_at : TIMESTAMP
}

entity "Outbox" as outbox {
    primary_key(id) : UUID
    not_null(event_type) : VARCHAR(100)
    not_null(aggregate_id) : UUID
    not_null(payload) : JSONB
    created_at : TIMESTAMP
    published_at : TIMESTAMP
}

entity "BatchEligibleLabeler" as eligible {
    primary_key(batch_id) : UUID <<fk>>
    primary_key(labeler_id) : UUID <<fk>>
    routed_at : TIMESTAMP
}

batch ||--o{ assignment : "has"
batch ||--o{ eligible : "routed to"
profile ||--o{ eligible : "eligible for"
batch ||--o{ outbox : "publishes events"
@enduml
```

**Layer Responsibilities:**

| Layer | Responsibility | Dependencies |
|-------|----------------|--------------|
| **API** | HTTP interface, request validation | Application |
| **Application** | Use cases, orchestration | Domain, Infrastructure |
| **Domain** | Business rules, invariants | None (pure) |
| **Infrastructure** | Persistence, messaging | External systems |

---

### 3.2 Process View (Behavior)

#### 3.2.1 Batch Creation Flow

```plantuml
@startuml Batch_Creation_Flow
participant "Prelabeling Service" as PL
participant "Kafka Consumer" as KC
participant "BatchCreatorHandler" as BC
participant "Batch Aggregate" as BA
participant "PriorityCalculator" as PC
participant "PricingCalculator" as PRC
participant "RoutingEngine" as RE
participant "LabelerProfile" as LP
participant "BatchRepository" as BR
participant "OutboxStore" as OB

PL -> KC : PrelabelCompleted event
activate KC
KC -> BC : handle(event)
activate BC
BC -> BC : Check idempotency (source_item_id)
alt New item
    BC -> BA : create(segments, metadata)
    activate BA
    BA -> PC : calculate_priority()
    PC --> BA : Priority(score=850)
    BA -> PRC : calculate_earning()
    PRC --> BA : Money(USD, 12.50)
    deactivate BA
    
    == Routing Phase ==
    BC -> RE : route(batch)
    activate RE
    RE -> LP : get_eligible_labelers(required_skills)
    LP --> RE : [labeler1_id, labeler2_id, ...]
    RE --> BC : eligible_labeler_ids
    deactivate RE
    
    BC -> BR : save(batch, eligible_labeler_ids)
    activate BR
    note over BR, OB : Same transaction (batch + eligible_labelers + outbox)
    BR -> OB : store(BatchCreated event)
    BR -> OB : store(BatchRouted event with eligible_ids)
    BR --> BC : committed
    deactivate BR
else Already exists
    BC --> KC : Skip (idempotent)
end
deactivate BC
deactivate KC
@enduml
```

#### 3.2.2 Pool-Based Claim Flow

```plantuml
@startuml Pool_Based_Claim_Flow
participant "Labeler" as LB
participant "Pool Routes" as API
participant "RoutingEngine" as RE
participant "LabelerProfile" as LP
participant "BatchRepository" as BR
participant "Batch Aggregate" as BA
participant "RedisLockManager" as RL
participant "OutboxStore" as OB

LB -> API : GET /v1/pool
activate API
API -> LP : get_profile(labeler_id)
LP --> API : skills, rating, active_count
API -> RE : filter_available_batches(profile)
activate RE
RE -> BR : search(status=QUEUED, skills=profile.skills)
BR --> RE : [batch1, batch2, batch3]
RE --> API : filtered_batches
deactivate RE
API --> LB : Available batches list
deactivate API

LB -> API : POST /v1/batches/{id}/claim
activate API
API -> BR : get_by_id(batch_id)
BR --> API : batch
API -> BA : claim(labeler_id)
activate BA
alt Available
    BA -> BA : status = CLAIMED
    BA -> BA : emit(BatchClaimed)
    API -> BR : save(batch)
    activate BR
    note over BR, OB : Same transaction
    BR -> OB : store(BatchClaimed event)
    BR --> API : committed
    deactivate BR
    API -> RL : set_lock(batch_id, ttl=4h)
    RL --> API : lock_acquired
    API --> LB : 200 OK
else Already claimed
    BA --> API : BatchNotAvailableError
    API --> LB : 409 Conflict
end
deactivate BA
deactivate API
@enduml
```

#### 3.2.3 Lock Expiry Flow

```plantuml
@startuml Lock_Expiry_Flow
participant "Redis" as RD
participant "RedisLockManager" as RL
participant "Batch Aggregate" as BA
participant "BatchRepository" as BR
participant "OutboxStore" as OB

note over RD : TTL expires for batch_lock:{id}
RD -> RL : Keyspace notification (expired)
activate RL
RL -> BR : get_by_id(batch_id)
BR --> RL : batch
RL -> BA : unlock(reason=TIMEOUT)
activate BA
BA -> BA : status = QUEUED
BA -> BA : emit(BatchUnlocked)
deactivate BA
RL -> BR : save(batch)
activate BR
BR -> OB : store(BatchUnlocked event)
BR --> RL : committed
deactivate BR
deactivate RL
@enduml
```

---

### 3.3 Development View (Implementation)

```
assignment-service/
├── .github/                       # CI/CD workflows
├── alembic/                       # Database Migrations (Auto-generated by Alembic)
│   └── versions/
├── src/
│   └── assignment/
│       ├── __init__.py
│       ├── config.py              # Environment variables (Pydantic Settings)
│       ├── container.py           # DI Container (Wiring dependencies)
│       ├── exceptions.py          # Global/Base exceptions
│       │
│       ├── api/                   # Interface Layer (Inbound REST)
│       │   ├── v1/
│       │   │   ├── routes/        # Batches, Pool, Health
│       │   │   └── schemas.py     # Pydantic DTOs (Request/Response)
│       │   ├── dependencies.py    # FastAPI dependencies (Get current user, etc.)
│       │   └── main.py            # FastAPI Entry Point (ASGI app)
│       │
│       ├── application/           # Application Layer (Use Cases)
│       │   ├── commands/          # Command Handlers (Write)
│       │   ├── queries/           # Query Handlers (Read)
│       │   ├── event_handlers/    # Domain Event Handlers (Internal side effects)
│       │   └── dtos.py            # Internal DTOs
│       │
│       ├── domain/                # Domain Layer (Pure Python, No Frameworks)
│       │   ├── aggregates/        # Batch aggregate
│       │   ├── entities/          # LabelerProfile, Assignment
│       │   ├── value_objects/     # Priority, Money, Skills
│       │   ├── services/          # Domain Services (Routing, Pricing)
│       │   └── events.py          # Domain Event Definitions
│       │
│       ├── infrastructure/        # Infrastructure Layer (Adapters)
│       │   ├── database/          # Relational DB
│       │   │   ├── session.py     # DB Connection/Session factory
│       │   │   └── models.py      # SQLAlchemy Models (Batch, Outbox, etc.)
│       │   ├── repositories/      # Repository Implementations
│       │   ├── messaging/         # Kafka Adapters
│       │   │   ├── producer.py
│       │   │   └── consumer.py
│       │   ├── cache/             # Redis Adapters (Locking)
│       │   └── outbox/            # Outbox Relay Implementation
│       │
│       └── entrypoints/           # Runtime Entry Points (Cmd)
│           ├── __init__.py
│           ├── run_consumer.py    # Script to start Kafka Consumer
│           └── run_relay.py       # Script to start Outbox Relay job
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── alembic.ini                    # Alembic config
├── docker-compose.yml             # Local dev environment
├── Dockerfile                     # Multi-stage build
├── pyproject.toml                 # Dependencies (Poetry)
└── README.md
```

#### 3.3.1 Component Responsibilities & Implementation Guide

This section defines **where to write code** for specific types of logic to maintain a clean architecture.

| Module/Layer | Purpose | What goes here? | Rule of Thumb |
|--------------|---------|-----------------|---------------|
| **`api`** | Entry point for HTTP requests. | Route definitions, Pydantic schemas (Request/Response), Dependency Injection wiring. | **NO business logic here.** Only Validation → Call Command → Return Response. |
| **`application`** | Orchestrates uses cases. | **Commands** (Write), **Queries** (Read), **Event Handlers**. | Fetches Aggregate from Repo → Calls Aggregate Method → Saves Repo. |
| **`domain`** | Pure business logic (The "Heart"). | **Aggregates** (Batch), **Value Objects** (Priority), **Domain Services** (RoutingEngine). | **NO infrastructure dependencies.** No SQL, No Kafka, No HTTP calls. Pure Python. |
| **`infrastructure`** | Adapters for external systems. | **Repositories** (SQLAlchemy implementation), **Messaging** (Kafka Producer), **Cache** (Redis). | Implements interfaces defined in Domain/Application. |
| **`entrypoints`** | Runtime scripts. | `run_consumer.py`, `run_relay.py`. | Glue code to start processes. |
| **`config`** | Configuration. | Pydantic Settings classes. | All environment variables must be defined here. |

#### 3.3.2 Implementation Workflows

**1. Adding a New Feature (e.g., "Cancel Batch")**
1.  **Domain:** Add `cancel()` method to `Batch` aggregate. Add `BatchCancelled` event.
2.  **Application:** Create `CancelBatchCommand` and `CancelBatchHandler`.
3.  **API:** Add `POST /batches/{id}/cancel` endpoint that calls the handler.

**2. Adding a New Query (e.g., "Get My History")**
1.  **Application:** Create `GetLabelerHistoryQuery` (DTO).
2.  **Infrastructure:** Implement raw SQL or optimized query in a specific Query Runner (can bypass Domain Aggregates for performance).
3.  **API:** Return result as Pydantic model.

**3. Handling an Event (e.g., "Quality Rejected")**
1.  **Infrastructure:** Update `consumer.py` to listen to topic.
2.  **Application:** Create `BatchRequeueHandler` for the event.
3.  **Domain:** Use `Batch.requeue()` method.

**Module Dependencies:**

```plantuml
@startuml Module_Dependencies
allow_mixing
component "API Layer" as API
component "Application Layer" as APP
component "Domain Layer" as DOM #90EE90
component "Infrastructure Layer" as INF #FFB6C1

API ..> APP : uses
API ..> DOM : uses (DTOs)
APP ..> DOM : uses
 INF ..|> DOM : implements interfaces
APP ..> INF : (runtime only, via DI)

note right of DOM : Core Business Logic\nNo external dependencies
note bottom of INF : Adapters for DB, Kafka, Redis
@enduml
```

> [!IMPORTANT]
> **Dependency Rule:** Domain layer has NO dependencies on other layers. Infrastructure adapts to domain interfaces.

---

### 3.4 Physical View (Deployment)

```plantuml
@startuml Deployment_View
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Deployment.puml

title Deployment View - Assignment Service

Deployment_Node(aws, "AWS Region: ap-southeast-1", "Cloud Infrastructure") {
    Deployment_Node(vpc, "VPC", "Virtual Private Cloud") {
        Deployment_Node(pub, "Public Subnet") {
            Container(alb, "Application Load Balancer", "AWS ALB", "SSL Termination, WAF")
        }
        
        Deployment_Node(priv_app, "Private Subnet - Application") {
            Container(api, "API Service", "ECS Fargate", "Python/FastAPI")
            Container(cons, "Kafka Consumer", "ECS Fargate", "Python/Faust")
            Container(relay, "Outbox Relay", "ECS Fargate", "Go/Debezium-like")
        }
        
        Deployment_Node(priv_data, "Private Subnet - Data") {
            ContainerDb(rds, "PostgreSQL", "RDS", "Primary DB")
            ContainerDb(redis, "Redis Cluster", "ElastiCache", "Distributed Lock & Cache")
        }
    }
    
    ContainerDb(msk, "Kafka Cluster", "Amazon MSK", "Event Broker")
}

Rel(alb, api, "Forwards requests", "HTTPS")
Rel(api, rds, "Reads/Writes", "SQL")
Rel(api, redis, "Acquires locks", "Redis Protocol")
Rel(cons, msk, "Consumes events", "Kafka Protocol")
Rel(cons, rds, "Writes", "SQL")
Rel(relay, rds, "Reads Outbox", "SQL")
Rel(relay, msk, "Publishes events", "Kafka Protocol")
@enduml
```

**Deployment Specifications:**

| Component | AWS Service | Sizing |
|-----------|-------------|--------|
| API | ECS Fargate | 2 vCPU, 4GB RAM, 2-10 tasks |
| Consumer | ECS Fargate | 1 vCPU, 2GB RAM, 2-4 tasks |
| Outbox Relay | ECS Fargate | 0.5 vCPU, 1GB RAM, 1 task |
| PostgreSQL | RDS | db.r6g.large, Multi-AZ |
| Redis | ElastiCache | cache.r6g.large, Cluster mode |
| Kafka | MSK | kafka.m5.large, 3 brokers |

**Configuration Management:**
- **Secrets:** AWS Secrets Manager (DB credentials, API keys) injected as env vars at runtime.
- **Environment Variables:** Managed via ECS Task Definitions (e.g., `DB_HOST`, `KAFKA_BROKERS`).
- **Feature Flags:** Semantic implementation via Redis or LaunchDarkly.

**Observability Strategy:**
- **Logs:** JSON structured logs pushed to CloudWatch Logs (or Datadog).
- **Metrics:** Prometheus/Grafana or Datadog. Key metrics:
    - Business: `batch_claimed_total`, `batch_submitted_total`, `pool_empty_count`.
    - System: `http_request_latency_p95`, `kafka_consumer_lag`, `db_connection_pool_usage`.
- **Tracing:** OpenTelemetry (OTEL) for distributed tracing across services (Prelabeling → Assignment → QA).

**Security:**
- **Network:** Services in private subnets, no public IP. Database allowed only from App Security Group.
- **WAF:** AWS WAF attached to ALB (Rate limiting, SQLi protection).
- **IAM:** Least privilege roles for ECS Tasks (e.g., only allow `rds-db:connect` and `s3:GetObject`).

**Database Indexing Strategy (Optimized):**

```sql
-- Pool query optimization (pre-routed)
CREATE INDEX idx_eligible_labeler ON batch_eligible_labelers (labeler_id);
-- NOTE: idx_eligible_batch REMOVED - redundant with composite PK (batch_id, labeler_id)

-- Batch status filtering
CREATE INDEX idx_batches_status ON batches (status);

-- Priority ordering for pool
CREATE INDEX idx_batches_priority ON batches (priority_score DESC) WHERE status = 'QUEUED';

-- NOTE: GIN index on required_skills REMOVED - pre-routing makes skill filtering unnecessary
-- Analytics queries should use Read Replica or Data Warehouse

-- Outbox processing
CREATE INDEX idx_outbox_unpublished ON outbox (created_at) WHERE published_at IS NULL;
```

> [!IMPORTANT]
> **Cleanup Strategy:** `batch_eligible_labelers` table must be cleaned when batch reaches terminal state (SUBMITTED/EXPIRED) to prevent unbounded growth. Use `ON DELETE CASCADE` or explicit cleanup handler.

---

### 3.5 Scenarios View (Use Cases)

#### Scenario 1: Labeler Claims Batch from Pool

```plantuml
@startuml Scenario_1_Claim_Batch
start
:Labeler opens app;
:GET /v1/pool;
:See available batches;
:Select batch;
:POST /v1/batches/{id}/claim;
if (Success?) then (Yes)
    :Start labeling;
    stop
else (No: 409)
    :Batch already claimed;
    :Return to pool list;
    stop
endif
@enduml
```

**Preconditions:**
- Labeler is authenticated
- Labeler has verified skills matching batch requirements
- Labeler has capacity (active_batches < max)

**Postconditions:**
- Batch status changed to CLAIMED
- Lock set in Redis with TTL
- BatchClaimed event published

#### Scenario 2: Lock Expiry and Requeue

```plantuml
@startuml Scenario_2_Lock_Expiry
start
:Labeler claims batch;
:Labeler starts work;
:Lock timer: 4 hours;
if (Work completed?) then (Yes)
    :Submit batch;
    stop
else (No: Timeout)
    :Redis TTL expires;
    :Keyspace notification;
    :Unlock batch;
    :Batch returns to pool;
    :Another labeler can claim;
    stop
endif
@enduml
```

**Business Rule:**
- Checkpoint is preserved when batch is unlocked
- Next labeler continues from checkpoint, not from scratch
- Partial payment calculated based on completed_task_count

#### Scenario 3: Quality Rejection and Rework

```plantuml
@startuml Scenario_3_Quality_Rejection
start
:Labeler submits batch;
:BatchSubmitted event;
:QA Service reviews;
if (Quality passed?) then (Yes)
    :QualityApproved event;
    :Wallet Service processes payment;
    stop
else (No)
    :QualityRejected event;
    :Assignment Service receives;
    :BatchRequeueHandler;
    :Calculate Rejection Count;
    :Batch status → QUEUED;
    :Batch returns to pool;
    :Different labeler claims;
    stop
endif
@enduml
```

**Business Rules:**
- Rejected batch preserves `rejection_reason` and `rejection_count`
- Previous labeler may be excluded from reclaiming (configurable policy)
- If `rejection_count >= max_rejections`, batch escalates to Admin review
- Checkpoint is reset or preserved based on rejection type (full rework vs partial fix)

---

## 4. Architecture Decision Records (ADRs)

### ADR-001: Event-Driven Labeler Profile Replication

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Original design called User Profile Service synchronously during routing |
| **Problem** | Tight coupling, latency, single point of failure |
| **Decision** | Replicate labeler profiles locally via event subscription |
| **Consequences** | + Autonomous service, no sync dependencies<br>+ Better performance<br>- Eventual consistency (acceptable)<br>- Additional storage |

**Implementation:**
- Subscribe to `SkillVerified`, `RatingUpdated`, `LabelerCreated` events
- Maintain `labeler_profiles` table locally
- Query local data during routing

---

### ADR-002: Pre-Routed Targeted Pool

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Original fan-out (N=3) caused race condition UX issues. Simple pool-based broadcast wastes notifications. |
| **Problem** | (1) Race condition frustration with fan-out. (2) Broadcast notifications to ineligible labelers is wasteful. |
| **Decision** | **Pre-routed targeted pool**: Route batches to eligible labelers at creation time, send targeted notifications. |
| **Consequences** | + Targeted notifications (higher engagement)<br>+ Smaller query scope (only pre-routed batches)<br>+ Better UX (labeler only sees relevant work)<br>- Additional M:N storage<br>- Need re-routing logic on profile changes |

**Implementation:**

1. **On BatchCreated:** `RoutingEngine.match(batch.required_skills)` → Returns `List[eligible_labeler_ids]`
2. **Store:** Insert into `batch_eligible_labelers` table (M:N relationship)
3. **Publish:** `BatchRouted` event with `eligible_labeler_ids` payload
4. **Notification Service:** Receives `BatchRouted` → Sends targeted push/email to **only** eligible labelers
5. **Pool Query:** `GET /v1/pool` returns batches WHERE `labeler_id IN batch_eligible_labelers`

```sql
-- Pool query (optimized)
SELECT b.* FROM batches b
JOIN batch_eligible_labelers bel ON b.id = bel.batch_id
WHERE bel.labeler_id = :current_labeler_id
  AND b.status = 'QUEUED'
ORDER BY b.priority_score DESC;
```

> [!NOTE]
> **Re-routing Policy:** When a labeler gains new skills (SkillVerified event), existing QUEUED batches are NOT re-routed to them. Only new batches will consider updated skills. This simplifies implementation and avoids notification spam.

---

### ADR-003: Redis-Based Lock Expiry with Keyspace Notifications

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Cron job polling every 1 minute had 59-second maximum delay |
| **Problem** | Latency in lock expiry, database load from frequent polling |
| **Decision** | Use Redis TTL and Keyspace Notifications for immediate expiry |
| **Consequences** | + Near-instant expiry<br>+ No database polling<br>- Redis dependency<br>- Need safety net for Redis failures |

**Implementation:**
- `SET batch_lock:{id} {labeler_id} EX {ttl} NX`
- Subscribe to `__keyevent@0__:expired` channel
- Safety net: Scheduler job every 5 minutes (reduced from 1 minute)

> [!WARNING]
> **Risk Mitigation (Fire and Forget):** Redis Pub/Sub is fire-and-forget. If the consumer is down when a key expires, the event is lost permanently.
> 
> **Accepted Trade-off:** Maximum 5-minute delay is acceptable for batch unlock. The safety net scheduler queries `WHERE status = 'LOCKED' AND locked_until < NOW()` to catch any missed expirations.
> 
> **Alternative (if stricter SLA required):** Use Kafka Delayed Topic or RabbitMQ x-delayed-message for guaranteed delivery.

---

### ADR-004: Transactional Outbox Pattern

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Unclear whether events dispatched inside or outside DB transaction |
| **Problem** | Risk of inconsistency: commit succeeds but event publish fails |
| **Decision** | Transactional Outbox: save events in same transaction, relay separately |
| **Consequences** | + Guaranteed at-least-once delivery<br>+ Audit trail of all events<br>- Additional relay process<br>- Slight latency (poll interval) |

**Implementation:**
- `outbox` table with `published_at` column
- Outbox Relay polls every 10 seconds
- Marks events as published after Kafka ack

---

### ADR-005: Checkpoint Mechanism for Partial Completion

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Unclear what happens when labeler abandons partially completed batch |
| **Problem** | Next labeler might redo work; payment calculation unclear |
| **Decision** | Track `completed_task_count` as checkpoint; support partial payment |
| **Consequences** | + Work is not lost<br>+ Fair payment distribution<br>- Complexity in pricing<br>- Need progress update API |

**Implementation:**
- `PATCH /v1/batches/{id}/progress` updates checkpoint
- `completed_task_count` persisted in batch
- Pricing: 10% penalty for abandoned work, pro-rata split

---

### ADR-006: Idempotency via UNIQUE Constraint

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Kafka provides at-least-once delivery; duplicate messages possible |
| **Problem** | PrelabelCompleted could create duplicate batches |
| **Decision** | UNIQUE constraint on `source_item_id` in batches table |
| **Consequences** | + Simple, database-enforced<br>+ No application-level check needed<br>- Constraint violation handling required |

**Implementation:**
- `CONSTRAINT uq_source_item UNIQUE (source_item_id)`
- Handler catches constraint violation and skips

> [!IMPORTANT]
> **Poison Pill Prevention:** When `IntegrityError` (duplicate key) is raised, the handler MUST catch it explicitly and acknowledge (commit) the Kafka message. Do NOT let it propagate as an exception, which would cause infinite retry and partition blocking.
>
> ```python
> try:
>     batch_repo.save(batch)
> except IntegrityError:
>     logger.info(f"Duplicate source_item_id={event.source_item_id}, skipping")
>     return  # ACK the message, move on
> ```

---

### ADR-007: Simplified Batch Aggregate (Lazy Task Loading)

| Field | Value |
|-------|-------|
| **Status** | Accepted |
| **Date** | 2025-12-28 |
| **Context** | Original Batch aggregate contained list of Tasks |
| **Problem** | Large batches (100-500 tasks) cause memory overhead for simple operations |
| **Decision** | Batch aggregate only contains task_count; Tasks loaded separately |
| **Consequences** | + Better performance for status changes<br>+ Reduced memory footprint<br>- Separate query for task details<br>- Weaker consistency boundary |

**Implementation:**
- `task_count` and `completed_task_count` in Batch
- Tasks queried separately when needed
- Aggregate invariants focus on batch-level state

> [!NOTE]
> **Lightweight CQRS Pattern:**
> - **Command Model (Write):** `Batch Aggregate` handles state transitions (`claim`, `lock`, `submit`). Does not load task details.
> - **Read Model (Query):** `GET /v1/batches/{id}` uses direct JOIN query (`SELECT b.*, t.* FROM batches b JOIN tasks t ON ...`) to return full batch with tasks for Labeler UI.
> 
> This separation optimizes write operations while providing rich read responses.

---

## 5. Event Flow Specifications

### 5.1 Events Consumed

| Event | Source | Topic | Handler | Description |
|-------|--------|-------|---------|-------------|
| `PrelabelCompleted` | Prelabeling | `prelabeling-events` | `BatchCreatorHandler` | Triggers batch creation |
| `SkillVerified` | User Profile | `user-profile-events` | `LabelerProfileSync` | Updates local skill cache |
| `RatingUpdated` | User Profile | `user-profile-events` | `LabelerProfileSync` | Updates local rating cache |
| `LabelerCreated` | User Profile | `user-profile-events` | `LabelerProfileSync` | Creates local profile record |
| `QualityRejected` | Quality Assurance | `quality-assurance-events` | `BatchRequeueHandler` | **Resets batch to QUEUED** (not REWORK) |

### 5.2 Events Published

| Event | Trigger | Topic | Consumers | Schema |
|-------|---------|-------|-----------|--------|
| `BatchCreated` | Batch created from prelabel | `task-assignment-events` | Monitoring | See 5.3.1 |
| `BatchRouted` | After routing to eligible labelers | `task-assignment-events` | **Notification** | See 5.3.7 |
| `BatchClaimed` | Labeler claims batch | `task-assignment-events` | Labeling | See 5.3.2 |
| `BatchLocked` | Labeler starts work | `task-assignment-events` | Monitoring | See 5.3.3 |
| `BatchUnlocked` | Lock expires or manual | `task-assignment-events` | Monitoring | See 5.3.4 |
| `BatchSubmitted` | Labeler submits work | `task-assignment-events` | **Quality Assurance** | See 5.3.5 |
| `BatchExpired` | Deadline passed | `task-assignment-events` | Quality Assurance | See 5.3.6 |

> [!NOTE]
> **Routing Flow**: `BatchCreated` → `RoutingEngine.match()` → `BatchRouted` (with `eligible_labeler_ids`) → Notification Service sends **targeted** push/email to eligible labelers only.
>
> **Payment Flow**: `BatchSubmitted` → Quality Assurance Service (quality check, human review, metrics) → `QualityApproved` → Wallet Service. Assignment Service does not interact directly with Wallet.

### 5.3 Event Schemas

#### 5.3.1 BatchCreated

```json
{
  "event_id": "uuid",
  "event_type": "BatchCreated",
  "version": "1.0",
  "timestamp": "2025-12-28T10:00:00Z",
  "correlation_id": "data-item-abc123",
  "aggregate_type": "Batch",
  "aggregate_id": "batch-uuid",
  "payload": {
    "batch_id": "uuid",
    "name": "Audio Batch #12345",
    "task_count": 50,
    "required_skills": ["asr", "english"],
    "quality_tier": "standard",
    "difficulty": "medium",
    "priority_score": 850,
    "estimated_duration_minutes": 45,
    "earning_amount": {
      "amount": "12.50",
      "currency": "USD"
    }
  }
}
```

#### 5.3.2 BatchClaimed

```json
{
  "event_id": "uuid",
  "event_type": "BatchClaimed",
  "version": "1.0",
  "timestamp": "2025-12-28T10:05:00Z",
  "correlation_id": "data-item-abc123",
  "causation_id": "event-id-of-BatchCreated",
  "aggregate_type": "Batch",
  "aggregate_id": "batch-uuid",
  "payload": {
    "batch_id": "uuid",
    "labeler_id": "uuid",
    "claimed_at": "2025-12-28T10:05:00Z",
    "lock_expires_at": "2025-12-28T14:05:00Z"
  }
}
```

#### 5.3.3 BatchLocked

```json
{
  "event_id": "uuid",
  "event_type": "BatchLocked",
  "version": "1.0",
  "timestamp": "2025-12-28T10:06:00Z",
  "aggregate_type": "Batch",
  "aggregate_id": "batch-uuid",
  "payload": {
    "batch_id": "uuid",
    "labeler_id": "uuid",
    "locked_until": "2025-12-28T14:06:00Z"
  }
}
```

#### 5.3.4 BatchUnlocked

```json
{
  "event_id": "uuid",
  "event_type": "BatchUnlocked",
  "version": "1.0",
  "timestamp": "2025-12-28T14:06:00Z",
  "aggregate_type": "Batch",
  "aggregate_id": "batch-uuid",
  "payload": {
    "batch_id": "uuid",
    "labeler_id": "uuid",
    "reason": "TIMEOUT",
    "progress_percentage": 45.0,
    "completed_task_count": 23,
    "total_task_count": 50
  }
}
```

#### 5.3.5 BatchSubmitted

```json
{
  "event_id": "uuid",
  "event_type": "BatchSubmitted",
  "version": "1.0",
  "timestamp": "2025-12-28T12:30:00Z",
  "aggregate_type": "Batch",
  "aggregate_id": "batch-uuid",
  "payload": {
    "batch_id": "uuid",
    "labeler_id": "uuid",
    "submitted_at": "2025-12-28T12:30:00Z",
    "total_duration_minutes": 38,
    "earning_amount": {
      "amount": "12.50",
      "currency": "USD"
    }
  }
}
```

#### 5.3.6 BatchExpired

```json
{
  "event_id": "uuid",
  "event_type": "BatchExpired",
  "version": "1.0",
  "timestamp": "2025-12-28T18:00:00Z",
  "aggregate_type": "Batch",
  "aggregate_id": "batch-uuid",
  "payload": {
    "batch_id": "uuid",
    "deadline": "2025-12-28T17:00:00Z",
    "last_status": "QUEUED",
    "escalation_required": true
  }
}
```

---

## 6. Integration Patterns

### 6.1 Pattern Summary

```plantuml
@startuml Integration_Pattern_Summary
left to right direction

package "Upstream (Publishers)" {
    [Prelabeling] as PL
    [User Profile] as UP
    [Quality Assurance] as QA_UP
}

package "Assignment Service" {
    [Assignment Service] as AS
    [Local Profiles] as LP
}

package "Downstream (Consumers)" {
    [Labeling] as LB
    [Notification] as NT
    [Quality Assurance] as QA_DOWN
}

PL --> AS : PrelabelCompleted
UP --> LP : Skill/Rating events
QA_UP --> AS : QualityRejected
LP ..> AS : Query

AS --> LB : BatchClaimed
AS --> NT : BatchRouted
AS --> QA_DOWN : BatchSubmitted
@enduml
```

### 6.2 Integration Contracts

#### 6.2.1 With Prelabeling Service (Upstream)

| Aspect | Specification |
|--------|---------------|
| **Pattern** | Event-Driven (Async) |
| **Topic** | `prelabeling-events` |
| **Event** | `PrelabelCompleted` |
| **Consumer Group** | `assignment-service` |
| **Idempotency** | UNIQUE(source_item_id) |
| **Error Handling** | DLQ after 3 retries |

#### 6.2.2 With User Profile Service (Upstream)

| Aspect | Specification |
|--------|---------------|
| **Pattern** | Event-Driven Replication |
| **Topic** | `user-profile-events` |
| **Events** | `SkillVerified`, `RatingUpdated`, `LabelerCreated` |
| **Consumer Group** | `assignment-service` |
| **Local Storage** | `labeler_profiles` table |
| **Staleness Tolerance** | < 1 minute (eventual consistency) |

#### 6.2.3 With Labeling Service (Downstream)

| Aspect | Specification |
|--------|---------------|
| **Pattern** | Event-Driven (Async) |
| **Topic** | `task-assignment-events` |
| **Events** | `BatchClaimed`, `BatchLocked` |
| **Expected Latency** | < 100ms (outbox relay) |

#### 6.2.4 With Quality Assurance Service (Downstream)

| Aspect | Specification |
|--------|---------------|
| **Pattern** | Event-Driven (Async) |
| **Topic** | `task-assignment-events` |
| **Event** | `BatchSubmitted` |
| **Ordering** | Partition by batch_id |
| **Note** | QA Service handles quality review, then publishes `QualityApproved` to Wallet |

---

## 7. Non-Functional Requirements

### 7.1 Performance

| Metric | Target | Measurement |
|--------|--------|-------------|
| Pool query latency | < 100ms (p95) | API response time |
| Claim operation latency | < 200ms (p95) | API response time |
| Lock expiry delay | < 1 second | Time from TTL to requeue |
| Event publish latency | < 500ms | Outbox to Kafka |

### 7.2 Scalability

| Dimension | Target |
|-----------|--------|
| Concurrent batches | 100,000+ |
| Claims per second | 100 TPS |
| Events per second | 500 EPS |
| Labeler profiles | 50,000+ |

### 7.3 Availability

| Aspect | Target |
|--------|--------|
| Service uptime | 99.9% |
| RTO (Recovery Time) | 15 minutes |
| RPO (Recovery Point) | 0 (Redis replication) |

### 7.4 Security

| Aspect | Implementation |
|--------|----------------|
| Authentication | JWT (from Identity Service) |
| Authorization | RBAC (labeler can only claim/lock own) |
| Data encryption | TLS in transit, AES at rest |
| Audit logging | All state changes logged |

---

## 8. Compliance Matrix

### 8.1 ISO/IEC/IEEE 42010:2011 Compliance

| Requirement | Section | Status |
|-------------|---------|--------|
| Stakeholder identification | 1.3 | ✅ |
| Concern identification | 1.3 | ✅ |
| Architectural viewpoints | 2, 3 | ✅ |
| Architectural views | 2, 3 | ✅ |
| View consistency | Cross-references | ✅ |
| Architecture rationale | ADRs (Section 4) | ✅ |

### 8.2 C4 Model Compliance

| Level | Diagram | Status |
|-------|---------|--------|
| 1 - Context | 2.1 | ✅ |
| 2 - Container | 2.2 | ✅ |
| 3 - Component | 2.3 | ✅ |
| 4 - Code | 2.4 | ✅ |

### 8.3 4+1 View Model Compliance

| View | Section | Status |
|------|---------|--------|
| Logical | 3.1 | ✅ |
| Process | 3.2 | ✅ |
| Development | 3.3 | ✅ |
| Physical | 3.4 | ✅ |
| Scenarios | 3.5 | ✅ |

---

## Related Documents

- [Implementation Plan v1.3](./IMPLEMENTATION_PLAN_v1.3.md)
- [DDD Strategic Design v0.2](./DDD_STRATEGIC_DESIGN_V0.2.md)
- [Tactical Design Details v1.3](./TaskAssignmentDetails_v1.3.md)
- [Event Catalog v0.3](./EVENT_CATALOG_v0.3.md)
- [Plan Review](./review/review_for_plan_v1.0.md)

---

## Appendix A: Implementation Gotchas

### A.1 REWORK Status and Pool Query

**Problem:** If requeue sets status to `REWORK`, but Pool query uses `WHERE status = 'QUEUED'`, rejected batches become invisible.

**Solution:** `RequeueBatch` command resets status to **QUEUED**. Use `rejection_count` and `rejection_reason` columns for tracking.

```sql
-- Pool query always uses:
WHERE status = 'QUEUED'
```

### A.2 batch_eligible_labelers Table Cleanup

**Problem:** Pre-routing data becomes stale when batch completes. Without cleanup, table grows unbounded.

**Solution:** 
- FK with `ON DELETE CASCADE` or
- `BatchCompletionHandler` deletes routing data when `BatchSubmitted`/`BatchExpired`

```sql
-- Table definition includes:
REFERENCES batches(id) ON DELETE CASCADE

-- Or explicit cleanup:
DELETE FROM batch_eligible_labelers WHERE batch_id = :batch_id;
```

### A.3 Idempotent UnlockBatch

**Problem:** Race condition between Redis keyspace notification and Safety Net scheduler may trigger duplicate unlocks.

**Solution:** `UnlockBatch` command checks status before update (idempotent).

```python
if batch.status != BatchStatus.LOCKED:
    return False  # Already unlocked, skip
```
