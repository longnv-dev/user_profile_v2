# Event Catalog: Assignment Service

**Document ID:** ADLP-ARCH-EVT-v0.2  
**Version:** 0.2  
**Date:** 28 December 2025  
**Status:** Draft for Review  
**Bounded Context:** Task Assignment (Core Domain)  
**Compliance:** AsyncAPI 3.0, CloudEvents 1.0

---

## 1. Overview

This catalog defines all domain events produced and consumed by the Assignment Service. All events follow the **CloudEvents 1.0** specification and are transported via **Apache Kafka**.

### 1.1 Event Naming Convention

```
{BoundedContext}.{AggregateType}.{EventName}
```

Example: `assignment.batch.claimed`

### 1.2 Event Envelope

All events share a common envelope structure:

```json
{
  "specversion": "1.0",
  "type": "assignment.batch.claimed",
  "source": "/assignment-service",
  "id": "uuid",
  "time": "2025-12-28T10:00:00Z",
  "datacontenttype": "application/json",
  "correlationid": "workflow-uuid",
  "causationid": "previous-event-uuid",
  "data": { ... }
}
```

---

## 2. Events Published

### 2.1 BatchCreated

| Field | Value |
|-------|-------|
| **Event Type** | `assignment.batch.created` |
| **Topic** | `task-assignment-events` |
| **Trigger** | PrelabelCompleted event received |
| **Consumers** | Notification Service |
| **Ordering** | Partition by `source_item_id` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "name": "string",
  "source_item_id": "uuid",
  "task_count": "integer",
  "required_skills": ["string"],
  "quality_tier": "basic|standard|premium",
  "difficulty": "easy|medium|hard",
  "priority_score": "integer (0-1000)",
  "estimated_duration_minutes": "integer",
  "earning_amount": {
    "amount": "decimal",
    "currency": "USD|VND"
  },
  "deadline": "ISO8601 timestamp (optional)"
}
```

**Example:**

```json
{
  "batch_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "name": "Audio Batch #12345",
  "source_item_id": "f0e9d8c7-b6a5-4321-fedc-ba0987654321",
  "task_count": 50,
  "required_skills": ["asr", "english"],
  "quality_tier": "standard",
  "difficulty": "medium",
  "priority_score": 850,
  "estimated_duration_minutes": 45,
  "earning_amount": {
    "amount": "12.50",
    "currency": "USD"
  },
  "deadline": "2025-12-29T18:00:00Z"
}
```

---

### 2.2 BatchClaimed

| Field | Value |
|-------|-------|
| **Event Type** | `assignment.batch.claimed` |
| **Topic** | `task-assignment-events` |
| **Trigger** | Labeler successfully claims batch from pool |
| **Consumers** | Labeling Service, Monitoring |
| **Ordering** | Partition by `batch_id` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "labeler_id": "uuid",
  "claimed_at": "ISO8601 timestamp",
  "lock_expires_at": "ISO8601 timestamp",
  "task_count": "integer",
  "priority_score": "integer"
}
```

**Business Rules:**
- Only one labeler can claim a batch at a time
- Lock is set immediately upon claim
- Labeling Service should prepare UI for this labeler

---

### 2.3 BatchLocked

| Field | Value |
|-------|-------|
| **Event Type** | `assignment.batch.locked` |
| **Topic** | `task-assignment-events` |
| **Trigger** | Labeler starts active work (first autosave) |
| **Consumers** | Monitoring Service |
| **Ordering** | Partition by `batch_id` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "labeler_id": "uuid",
  "locked_at": "ISO8601 timestamp",
  "locked_until": "ISO8601 timestamp"
}
```

---

### 2.4 BatchUnlocked

| Field | Value |
|-------|-------|
| **Event Type** | `assignment.batch.unlocked` |
| **Topic** | `task-assignment-events` |
| **Trigger** | Lock expires (timeout) or manual unlock |
| **Consumers** | Monitoring Service, Notification Service |
| **Ordering** | Partition by `batch_id` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "labeler_id": "uuid",
  "unlocked_at": "ISO8601 timestamp",
  "reason": "TIMEOUT|MANUAL|SYSTEM",
  "progress_percentage": "decimal (0-100)",
  "completed_task_count": "integer",
  "total_task_count": "integer"
}
```

**Business Rules:**
- Batch returns to pool with QUEUED status
- Checkpoint (completed_task_count) is preserved
- Next labeler continues from checkpoint

---

### 2.5 BatchSubmitted

| Field | Value |
|-------|-------|
| **Event Type** | `assignment.batch.submitted` |
| **Topic** | `task-assignment-events` |
| **Trigger** | Labeler completes all tasks and submits |
| **Consumers** | Quality Service, Wallet Service |
| **Ordering** | Partition by `labeler_id` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "labeler_id": "uuid",
  "submitted_at": "ISO8601 timestamp",
  "total_duration_minutes": "integer",
  "task_count": "integer",
  "earning_amount": {
    "amount": "decimal",
    "currency": "USD|VND"
  },
  "quality_tier": "basic|standard|premium"
}
```

**Downstream Actions:**
- Quality Service: Triggers quality evaluation
- Wallet Service: Credits earning to labeler wallet (after QA approval)

---

### 2.6 BatchExpired

| Field | Value |
|-------|-------|
| **Event Type** | `assignment.batch.expired` |
| **Topic** | `task-assignment-events` |
| **Trigger** | Batch deadline passed without submission |
| **Consumers** | Quality Service (escalation) |
| **Ordering** | Partition by `batch_id` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "deadline": "ISO8601 timestamp",
  "expired_at": "ISO8601 timestamp",
  "last_status": "QUEUED|CLAIMED|LOCKED",
  "last_labeler_id": "uuid (optional)",
  "escalation_required": "boolean"
}
```

---

## 3. Events Consumed

### 3.1 PrelabelCompleted

| Field | Value |
|-------|-------|
| **Event Type** | `prelabeling.job.completed` |
| **Topic** | `prelabeling-events` |
| **Source** | Prelabeling Service |
| **Consumer Group** | `assignment-service` |
| **Idempotency** | UNIQUE(source_item_id) |

**Payload Schema:**

```json
{
  "job_id": "uuid",
  "source_item_id": "uuid",
  "segments": [
    {
      "segment_id": "uuid",
      "start_time": "decimal (seconds)",
      "end_time": "decimal (seconds)",
      "prelabel_text": "string",
      "confidence": "decimal (0-1)"
    }
  ],
  "avg_confidence": "decimal",
  "model_id": "string",
  "model_version": "string",
  "completed_at": "ISO8601 timestamp"
}
```

**Handler Action:**
1. Check idempotency (source_item_id not exists)
2. Filter segments with confidence < threshold
3. Create Batch aggregate
4. Calculate priority and pricing
5. Emit BatchCreated event

---

### 3.2 SkillVerified

| Field | Value |
|-------|-------|
| **Event Type** | `userprofile.labeler.skill_verified` |
| **Topic** | `user-profile-events` |
| **Source** | User Profile Service |
| **Consumer Group** | `assignment-service` |

**Payload Schema:**

```json
{
  "labeler_id": "uuid",
  "skill": "string",
  "proficiency": "beginner|intermediate|expert",
  "verified_at": "ISO8601 timestamp",
  "verifier_id": "uuid (optional)"
}
```

**Handler Action:**
- Upsert local `labeler_profiles` table
- Add skill to `verified_skills` array

---

### 3.3 RatingUpdated

| Field | Value |
|-------|-------|
| **Event Type** | `userprofile.labeler.rating_updated` |
| **Topic** | `user-profile-events` |
| **Source** | User Profile Service |
| **Consumer Group** | `assignment-service` |

**Payload Schema:**

```json
{
  "labeler_id": "uuid",
  "previous_rating": "integer",
  "new_rating": "integer",
  "rating_change": "integer",
  "reason": "QUALITY_SCORE|REVIEW|PENALTY",
  "updated_at": "ISO8601 timestamp"
}
```

**Handler Action:**
- Update local `labeler_profiles.rating`
- Update `last_synced_at`

---

### 3.4 LabelerCreated

| Field | Value |
|-------|-------|
| **Event Type** | `userprofile.labeler.created` |
| **Topic** | `user-profile-events` |
| **Source** | User Profile Service |
| **Consumer Group** | `assignment-service` |

**Payload Schema:**

```json
{
  "labeler_id": "uuid",
  "initial_rating": "integer",
  "max_concurrent_batches": "integer",
  "preferred_timezone": "string",
  "created_at": "ISO8601 timestamp"
}
```

**Handler Action:**
- Insert new record in `labeler_profiles` table
- Initialize with empty skills, default values

---

## 4. Event Flow Diagrams

### 4.1 Happy Path: Batch Lifecycle

```mermaid
sequenceDiagram
    participant PL as Prelabeling
    participant AS as Assignment
    participant LB as Labeling
    participant QA as Quality
    participant WL as Wallet

    PL->>AS: PrelabelCompleted
    AS->>AS: Create Batch
    AS-->>LB: BatchCreated
    
    Note over AS: Labeler claims from pool
    AS-->>LB: BatchClaimed
    
    Note over AS: Labeler starts work
    AS-->>LB: BatchLocked
    
    Note over AS: Labeler completes
    AS-->>QA: BatchSubmitted
    AS-->>WL: BatchSubmitted
    
    QA->>WL: QualityApproved
    WL->>WL: Credit earnings
```

### 4.2 Error Path: Lock Timeout

```mermaid
sequenceDiagram
    participant AS as Assignment
    participant RD as Redis
    participant MN as Monitoring

    Note over AS: Labeler claims batch
    AS->>RD: SET lock with TTL
    
    Note over RD: 4 hours pass...
    RD->>AS: Keyspace Notification (expired)
    
    AS->>AS: Unlock batch
    AS-->>MN: BatchUnlocked (TIMEOUT)
    
    Note over AS: Batch returns to pool
```

---

## 5. Error Handling

### 5.1 Retry Policy

| Scenario | Retries | Backoff | DLQ |
|----------|---------|---------|-----|
| Transient failure | 3 | Exponential (1s, 2s, 4s) | Yes |
| Validation error | 0 | N/A | Yes |
| Duplicate (idempotent) | 0 | N/A | No (skip) |

### 5.2 Dead Letter Queue

| DLQ Topic | Source Events | Retention |
|-----------|---------------|-----------|
| `assignment-dlq` | All consumed events | 7 days |

**DLQ Message Format:**

```json
{
  "original_event": { ... },
  "error": {
    "type": "ValidationError",
    "message": "Invalid segment_id format",
    "timestamp": "ISO8601"
  },
  "retry_count": 3,
  "failed_at": "ISO8601"
}
```

---

## 6. Monitoring & Observability

### 6.1 Key Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `assignment.events.published.count` | Counter | Events published per type |
| `assignment.events.consumed.count` | Counter | Events consumed per type |
| `assignment.events.processing.latency` | Histogram | Time to process event |
| `assignment.events.dlq.count` | Counter | Events sent to DLQ |
| `assignment.outbox.pending.count` | Gauge | Unpublished events in outbox |

### 6.2 Alerts

| Alert | Condition | Severity |
|-------|-----------|----------|
| High DLQ rate | > 10 events/minute | Critical |
| Outbox backlog | > 1000 pending events | Warning |
| Consumer lag | > 5 minutes | Warning |

---

## Related Documents

- [Architecture Design v0.2](./ARCHITECTURE_DESIGN_v0.2.md)
- [Implementation Plan v0.2](./IMPLEMENTATION_PLAN_v0.2.md)
- [AsyncAPI Specification](./asyncapi.yaml) *(to be generated)*
