# Event Catalog: Assignment Service

**Document ID:** ADLP-ARCH-EVT-v0.3  
**Version:** 0.3  
**Date:** 28 December 2025  
**Status:** Approved  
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

(Same as v0.2)

### 3.2 SkillVerified

(Same as v0.2)

### 3.3 RatingUpdated

(Same as v0.2)

### 3.4 LabelerCreated

(Same as v0.2)

### 3.5 QualityRejected

| Field | Value |
|-------|-------|
| **Event Type** | `quality.batch.rejected` |
| **Topic** | `quality-assurance-events` |
| **Source** | Quality Assurance Service |
| **Consumer Group** | `assignment-service` |

**Payload Schema:**

```json
{
  "batch_id": "uuid",
  "labeler_id": "uuid",
  "rejection_reason": "string",
  "rejected_at": "ISO8601 timestamp"
}
```

**Handler Action (Updated v0.3):**
1. Update `rejection_count` (+1) and `rejection_reason`
2. **Reset Batch Status to QUEUED** (not REWORK) to re-appear in pool
3. Calculate new priority if needed

---

## 4. Event Flow Diagrams

(Updated scenarios to reflect new logic if needed)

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
    
    AS->>AS: Unlock batch (Idempotent Check)
    AS-->>MN: BatchUnlocked (TIMEOUT)
    
    Note over AS: Batch returns to pool (Status: QUEUED)
```

---

## 5. Error Handling

(Same as v0.2)

---

## 6. Monitoring & Observability

(Same as v0.2)

---

## Related Documents

- [Architecture Design v0.4](./ARCHITECTURE_DESIGN_v0.4.md)
- [Implementation Plan v1.3](./IMPLEMENTATION_PLAN_v1.3.md)
- [Task Assignment Details v1.3](./TaskAssignmentDetails_v1.3.md)
