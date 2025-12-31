# Architecture Design Document: User Profile S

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

title System Context Diagram - User Profile Service

LAYOUT_TOP_DOWN()
LAYOUT_WITH_LEGEND()

' ===== Layer 1: Actors (Top) =====
Person(labeler, "Labeler", "Person who labels data")
Person(admin, "Admin", "Platform administrator")

' ===== Layer 2: Core System (Middle) =====
System(userProfile, "User Profile Service", "Quản lý thông tin người dùng")

' ===== Layer 3: External Services (Bottom) =====
' Ordered: Inbound (left) -> Central -> Outbound (right)
System_Ext(prelabeling, "Prelabeling Service", "AI prelabeling")
System_Ext(assignment, "Assignment Service", "Skills & ratings")
System_Ext(qualityAssurance, "Quality Assurance Service", "Quality review, human review, metrics")
System_Ext(labeling, "Labeling Service", "Labeling UI")
System_Ext(notification, "Notification Service", "Push/email")
System_Ext(wallet, "Wallet Service", "Payments")

' ' ===== Relationships =====
' Actors -> Assignment Service
Rel_D(labeler, userProfile, "Change Info", "HTTPS")
Rel_D(admin, userProfile, "Change Info", "HTTPS")

' Inbound events (from external services)
Rel_D(userProfile, assignment , "LabelerProfile", "Kafka")
Rel_U(qualityAssurance, userProfile, "QualityReview", "Kafka")
Rel_D(userProfile, labeling , "LabelerProfile", "Kafka")
Rel_D(userProfile, notification , "LabelerProfile", "Kafka")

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

title Container Diagram - User Profile Service

' LAYOUT_TOP_DOWN()
LAYOUT_WITH_LEGEND()

Container_Boundary(user_profile_service, "User Profile Service") {
    Container(api, "FastAPI Application", "Python 3.11", "REST API endpoints for labeler profiles")
    Container(consumer, "Kafka Consumer", "Python", "Processes incoming events")
    ContainerDb(db, "PostgreSQL", "PostgreSQL 18", "Batches, assignments, labeler profiles")
}

System_Ext(kafka, "Kafka", "Apache Kafka 4.0", "Event streaming")

' Relationships
Rel(api, db, "Reads/Writes", "SQLAlchemy")
Rel(consumer, db, "Writes", "SQLAlchemy")
Rel_L(consumer, kafka, "Consumes events")

@enduml
```

**Container Responsibilities:**

| Container | Responsibility | Technology |
|-----------|----------------|------------|
| **FastAPI Application** | REST API, business logic | Python 3.11, FastAPI |
| **Kafka Consumer** | Event handlers for external events | confluent-kafka |
| **PostgreSQL** | Persistent storage | PostgreSQL 18 |



---

### 2.4 Level 4: Code Diagram (Labeler Aggregate)

```mermaid
classDiagram
    class Labeler {
        -id UUID
        -user_id UUID
        -profile Profile 
        -skills list[Skill]
        -rating Rating
        -preferences Preference
        -status LabelerStatus
        +add_skill() void
        +verify_skill(skill_id: UUID) void
        +remove_skill(skill: Skill)
        +update_profile(new_Profile: Profile) void
        +update_preferences(new_preferences:Preference) void
        +update_rating() void
    }

    class Profile {
        -id UUID
        -full_name UUID
        -profile str 
        -bio str
        -avatar_url str
        -country str
        -created_at datetime
        -updated_at datetime
    }

    class Skill {
        -id UUID
        -skill_type SkillType
        -value str 
        -proficiency Proficiency
        -verified bool
        -verified_by user_UUID
        -verified_at datetime
    }

    class Certification {
        -id UUID
        -skill Skill
        -issued_by str 
        -evidence_url str
        -issued_at datetime
        -expires_at datetime
        +is_expired() bool
    }

    class Rating {
        -id UUID
        -current int
        -history List[RatingHistory] 
        -total_batches_completed int
        -average_quality_score float
    }

    class RatingHistory {
        -id UUID
        -date datetime
        -score float
    }


    class LabelerStatus {
        <<enumeration>>
        ACTIVATE
        INACTIVATE
        SUSPENDED
    }

    class Proficiency {
        <<enumeration>>
        BEGINNER
        INTERMEDIATE
        EXPERT
    }

    class RatingChangeReason {
        <<enumeration>>
        QUALITY_ACCEPTED
        QUALITY_NEUTRAL
        QUALITY_PENALTY
    }

    class SkillType {
        <<enumeration>>
        LANGUAGE
        DOMAIN
        MODALITY
        TOOL
    }

    class RatingResult {
        <<value object>>
        -new_rating int
        -delta int
        -reason str
    }

    class Preference {
        <<value object>>
        -ui_theme: str
        -notification_email: bool
        -notification_push: bool
        -batch_alert_frequency: str
    }

    Labeler --> Profile
    Labeler ..> Certification
    Labeler --> Skill
    Labeler --> Rating
    Labeler --> Preference
    Labeler ..> LabelerStatus


    Skill ..> SkillType
    Skill ..> Proficiency

    Rating --> RatingHistory

    
```

---

## 3. 4+1 Architectural Views

### 3.1 Logical View (Structure)

> [!NOTE]
> **Component Structure:** See [Section 2.3 Level 3: Component Diagram](#23-level-3-component-diagram) for the complete component breakdown following C4 Model standards. This section focuses on the **Domain Model** to complement the static structure.

#### 3.1.1 Domain Model (Entity Relationship)

**Layer Responsibilities:**

| Layer | Responsibility | Dependencies |
|-------|----------------|--------------|
| **API** | HTTP interface, request validation | Application |
| **Application** | Use cases, orchestration | Domain, Infrastructure |
| **Domain** | Business rules, invariants | None (pure) |
| **Infrastructure** | Persistence, messaging | External systems |

---

### 3.2 Process View (Behavior)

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

**2. Adding a New Query (e.g., "Get My History")**

## 4. Architecture Decision Records (ADRs)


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
