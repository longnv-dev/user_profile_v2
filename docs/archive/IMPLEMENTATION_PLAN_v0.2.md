# Kế Hoạch Cài Đặt Assignment Service

**Phiên bản:** 0.2  
**Ngày tạo:** 28/12/2025  
**Cập nhật:** 28/12/2025 (Dựa trên phản biện v1.0)  
**Bounded Context:** Task Assignment (Core Domain)  
**Tham chiếu tài liệu:**
- [DDD Strategic Design V0.2](./DDD_STRATEGIC_DESIGN_V0.2.md)
- [TaskAssignmentDetails](./TaskAssignmentDetails.md)
- [Plan Review v1.0](./plan_review_1.md)

---

## Changelog từ v1.0

> [!IMPORTANT]
> Phiên bản này đã được cải thiện dựa trên phản biện tại `plan_review_1.md`. Các thay đổi chính:

| # | Vấn đề | Giải pháp trong v0.2 |
|---|--------|---------------------|
| 1 | Tight coupling với User Profile (REST sync) | **Event-driven replication** - Bảng `labeler_profiles` local |
| 2 | Fan-out gây race condition UX | **Pool-based model** - Labelers tự chọn từ queue |
| 3 | Dư thừa `prelabel_text` trong schema | **Loại bỏ** - Chỉ lưu metadata cần thiết |
| 4 | Lock Expiry bằng Cron Job có độ trễ | **Redis Keyspace Notifications** + Safety net job |
| 5 | Batch Aggregate chứa list Task | **Lazy loading** - Tách Task ra khỏi consistency boundary |
| 6 | Thiếu xử lý Partial Completion | **Checkpoint mechanism** với `completed_task_count` |
| 7 | Thiếu Idempotency cho Kafka | **UNIQUE constraint** trên `source_item_id` |
| 8 | Transaction/Event boundary không rõ | **Transactional Outbox Pattern** |

---

## 1. Tổng Quan

**Mục tiêu:** Xây dựng Assignment Service xử lý tạo batch, tính toán ưu tiên, routing thông minh dựa trên kỹ năng/rating labeler, quản lý lock/unlock và tự động reassign khi hết hạn.

**Tech Stack:**
- **Language:** Python 3.11+
- **Framework:** FastAPI
- **Database:** PostgreSQL (transactional data)
- **Message Broker:** Kafka (domain events)
- **Cache:** Redis (lock management, labeler cache, keyspace notifications)
- **Container:** Docker với deployment trên AWS ECS Fargate

---

## 2. Cấu Trúc Thư Mục

```
services/assignment/
├── docs/
│   └── IMPLEMENTATION_PLAN.md
├── src/
│   ├── assignment/
│   │   ├── __init__.py
│   │   ├── main.py                     # FastAPI application entry
│   │   ├── config.py                   # Configuration & settings
│   │   ├── dependencies.py             # DI container
│   │   │
│   │   ├── domain/                     # Domain layer (DDD tactical)
│   │   │   ├── __init__.py
│   │   │   ├── aggregates/
│   │   │   │   ├── __init__.py
│   │   │   │   └── batch.py            # Batch Aggregate Root (simplified)
│   │   │   ├── entities/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── task.py             # Task Entity (separate boundary)
│   │   │   │   ├── assignment.py       # Assignment Entity
│   │   │   │   └── labeler_profile.py  # [NEW] Local labeler cache entity
│   │   │   ├── value_objects/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── priority.py
│   │   │   │   ├── routing_rule.py
│   │   │   │   ├── money.py
│   │   │   │   └── batch_status.py
│   │   │   ├── events/
│   │   │   │   ├── __init__.py
│   │   │   │   └── batch_events.py
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── priority_calculator.py
│   │   │   │   ├── routing_engine.py   # [MODIFIED] Query local data
│   │   │   │   └── pricing_calculator.py
│   │   │   └── exceptions.py
│   │   │
│   │   ├── application/
│   │   │   ├── __init__.py
│   │   │   ├── commands/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── create_batch.py
│   │   │   │   ├── claim_batch.py      # [RENAMED] Pool-based claim
│   │   │   │   ├── lock_batch.py
│   │   │   │   ├── unlock_batch.py
│   │   │   │   └── submit_batch.py
│   │   │   ├── queries/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── get_batch.py
│   │   │   │   ├── search_available_batches.py  # [NEW] Pool query
│   │   │   │   └── get_labeler_batches.py
│   │   │   ├── event_handlers/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── prelabel_completed_handler.py
│   │   │   │   └── labeler_profile_handler.py   # [NEW] Sync labeler data
│   │   │   └── dtos.py
│   │   │
│   │   ├── infrastructure/
│   │   │   ├── __init__.py
│   │   │   ├── repositories/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── batch_repository.py
│   │   │   │   ├── assignment_repository.py
│   │   │   │   └── labeler_profile_repository.py  # [NEW]
│   │   │   ├── messaging/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── kafka_producer.py
│   │   │   │   ├── kafka_consumer.py
│   │   │   │   └── outbox_relay.py     # [NEW] Transactional outbox
│   │   │   ├── persistence/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py
│   │   │   │   ├── database.py
│   │   │   │   └── outbox.py           # [NEW] Outbox table model
│   │   │   ├── cache/
│   │   │   │   ├── __init__.py
│   │   │   │   └── redis_lock_manager.py  # [NEW] Redis-based expiry
│   │   │   └── scheduler/
│   │   │       ├── __init__.py
│   │   │       └── lock_expiry_job.py  # Safety net only
│   │   │
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── v1/
│   │       │   ├── __init__.py
│   │       │   ├── routes/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── batches.py
│   │       │   │   ├── pool.py         # [NEW] Pool endpoints
│   │       │   │   └── health.py
│   │       │   └── schemas.py
│   │       └── middleware.py
│   │
├── tests/
│   └── ...
├── alembic/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── alembic.ini
└── README.md
```

---

## 3. Chi Tiết Cài Đặt Theo Phase

### Phase 1: Domain Layer (Tuần 1)

#### 3.1.1 Aggregate Root: Batch (Simplified)

**File:** `src/assignment/domain/aggregates/batch.py`

```python
class Batch:
    """
    Aggregate Root - Batch (Simplified)
    
    Invariants:
    1. Một batch chỉ được claim bởi duy nhất một labeler tại một thời điểm
    2. Lock phải tự động expire sau TTL (managed by Redis)
    3. Không được submit nếu chưa claim hoặc còn task chưa hoàn thành
    4. Priority được recalculate khi metadata thay đổi
    
    Note: Task list được lazy load, không thuộc consistency boundary của Batch
    """
    
    def __init__(
        self, 
        batch_id: BatchId,
        name: str,
        source_item_id: UUID,
        task_count: int,           # Thay vì list[Task]
        quality_tier: QualityTier,
        difficulty: Difficulty,
        required_skills: list[str],
        estimated_duration_minutes: int
    ):
        self._id = batch_id
        self._name = name
        self._source_item_id = source_item_id
        self._task_count = task_count
        self._completed_task_count = 0  # Checkpoint tracking
        self._quality_tier = quality_tier
        self._difficulty = difficulty
        self._required_skills = required_skills
        self._estimated_duration = estimated_duration_minutes
        self._status = BatchStatus.QUEUED
        self._priority = None
        self._events: list[DomainEvent] = []
    
    def calculate_priority(self) -> Priority:
        """Tính priority score dựa trên tier, deadline, difficulty"""
        pass
    
    def claim(self, labeler_id: UserId) -> None:
        """
        Pool-based: Labeler tự claim batch từ queue.
        First-come-first-served với optimistic locking.
        """
        if self._status != BatchStatus.QUEUED:
            raise BatchNotAvailableError(self._id)
        
        self._status = BatchStatus.CLAIMED
        self._events.append(BatchClaimed(
            batch_id=self._id,
            labeler_id=labeler_id,
            claimed_at=datetime.utcnow()
        ))
    
    def lock(self, duration_hours: int) -> datetime:
        """Lock batch khi labeler bắt đầu làm. Returns lock expiry time."""
        if self._status != BatchStatus.CLAIMED:
            raise InvalidBatchStateError(self._id, self._status)
        
        self._status = BatchStatus.LOCKED
        locked_until = datetime.utcnow() + timedelta(hours=duration_hours)
        self._events.append(BatchLocked(
            batch_id=self._id,
            locked_until=locked_until
        ))
        return locked_until
    
    def update_progress(self, completed_count: int) -> None:
        """Checkpoint: Cập nhật tiến độ hoàn thành"""
        self._completed_task_count = completed_count
    
    def unlock(self, reason: UnlockReason) -> None:
        """Unlock batch (timeout hoặc manual)"""
        self._status = BatchStatus.QUEUED
        self._events.append(BatchUnlocked(
            batch_id=self._id,
            reason=reason,
            progress_percentage=self._completed_task_count / self._task_count
        ))
    
    def submit(self) -> None:
        """Submit batch sau khi labeling hoàn thành"""
        if self._completed_task_count < self._task_count:
            raise IncompleteTasksError(self._id, self._completed_task_count, self._task_count)
        
        self._status = BatchStatus.SUBMITTED
        self._events.append(BatchSubmitted(batch_id=self._id))
    
    @property
    def progress_percentage(self) -> float:
        return (self._completed_task_count / self._task_count) * 100
```

#### 3.1.2 Entity: LabelerProfile (Local Cache)

**File:** `src/assignment/domain/entities/labeler_profile.py`

```python
class LabelerProfile:
    """
    Replicated data from User Profile Service.
    Updated via event-driven sync (SkillVerified, RatingUpdated).
    """
    
    def __init__(
        self,
        labeler_id: UserId,
        verified_skills: list[str],
        rating: int,
        active_batch_count: int,
        max_concurrent_batches: int,
        preferred_timezone: str,
        last_synced_at: datetime
    ):
        self._labeler_id = labeler_id
        self._verified_skills = verified_skills
        self._rating = rating
        self._active_batch_count = active_batch_count
        self._max_concurrent_batches = max_concurrent_batches
        self._preferred_timezone = preferred_timezone
        self._last_synced_at = last_synced_at
    
    def can_work_on(self, required_skills: list[str], min_rating: int) -> bool:
        """Check if labeler qualifies for a batch"""
        has_skills = all(skill in self._verified_skills for skill in required_skills)
        meets_rating = self._rating >= min_rating
        has_capacity = self._active_batch_count < self._max_concurrent_batches
        return has_skills and meets_rating and has_capacity
    
    def update_from_event(self, event: LabelerProfileEvent) -> None:
        """Update local cache from external event"""
        if isinstance(event, SkillVerified):
            self._verified_skills.append(event.skill)
        elif isinstance(event, RatingUpdated):
            self._rating = event.new_rating
        self._last_synced_at = datetime.utcnow()
```

#### 3.1.3 Domain Services

| Service | File | Trách nhiệm | Thay đổi v0.2 |
|---------|------|-------------|---------------|
| `PriorityCalculator` | `services/priority_calculator.py` | Tính priority score | - |
| `RoutingEngine` | `services/routing_engine.py` | Filter batch pool theo labeler skills | **Query local `labeler_profiles`** |
| `PricingCalculator` | `services/pricing_calculator.py` | Tính earning_amount | Hỗ trợ partial payment |

---

### Phase 2: Infrastructure Layer (Tuần 2)

#### 3.2.1 PostgreSQL Schema (Revised)

```sql
-- Bảng batches (simplified)
CREATE TABLE batches (
    id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    source_item_id UUID NOT NULL,
    task_count INTEGER NOT NULL,
    completed_task_count INTEGER NOT NULL DEFAULT 0,  -- Checkpoint
    priority_score INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(50) NOT NULL DEFAULT 'queued',
    deadline TIMESTAMPTZ,
    difficulty VARCHAR(20) NOT NULL,
    quality_tier VARCHAR(20) NOT NULL,
    required_skills TEXT[] NOT NULL,                  -- Array of skills
    estimated_duration_minutes INTEGER NOT NULL,
    earning_amount DECIMAL(10,2) NOT NULL,
    earning_currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    claimed_at TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    version INTEGER NOT NULL DEFAULT 1,
    
    -- Idempotency constraint
    CONSTRAINT uq_source_item UNIQUE (source_item_id),
    
    CONSTRAINT chk_status CHECK (status IN ('queued', 'claimed', 'locked', 'submitted', 'expired')),
    CONSTRAINT chk_difficulty CHECK (difficulty IN ('easy', 'medium', 'hard')),
    CONSTRAINT chk_quality_tier CHECK (quality_tier IN ('basic', 'standard', 'premium'))
);

-- Bảng tasks (minimal - no content)
CREATE TABLE tasks (
    id UUID PRIMARY KEY,
    batch_id UUID NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    sequence_number INTEGER NOT NULL,
    estimated_duration_seconds INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    
    CONSTRAINT chk_task_status CHECK (status IN ('pending', 'in_progress', 'completed'))
);

-- Bảng assignments (with checkpoint)
CREATE TABLE assignments (
    id UUID PRIMARY KEY,
    batch_id UUID NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    labeler_id UUID NOT NULL,
    claimed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    locked_until TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    earning_amount DECIMAL(10,2),  -- Actual earnings (may differ if partial)
    
    CONSTRAINT uq_batch_assignment UNIQUE (batch_id)
);

-- [NEW] Bảng labeler_profiles (local cache)
CREATE TABLE labeler_profiles (
    labeler_id UUID PRIMARY KEY,
    verified_skills TEXT[] NOT NULL DEFAULT '{}',
    rating INTEGER NOT NULL DEFAULT 0,
    active_batch_count INTEGER NOT NULL DEFAULT 0,
    max_concurrent_batches INTEGER NOT NULL DEFAULT 3,
    preferred_timezone VARCHAR(50),
    last_synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- [NEW] Bảng outbox (Transactional Outbox Pattern)
CREATE TABLE outbox (
    id UUID PRIMARY KEY,
    aggregate_type VARCHAR(100) NOT NULL,
    aggregate_id UUID NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    published_at TIMESTAMPTZ,
    
    -- Index for polling unpublished events
    CONSTRAINT idx_outbox_unpublished 
);
CREATE INDEX idx_outbox_unpublished ON outbox(created_at) WHERE published_at IS NULL;

-- Indexes
CREATE INDEX idx_batches_status_priority ON batches(status, priority_score DESC);
CREATE INDEX idx_batches_skills ON batches USING GIN (required_skills);
CREATE INDEX idx_labeler_skills ON labeler_profiles USING GIN (verified_skills);
CREATE INDEX idx_assignments_labeler ON assignments(labeler_id);
```

#### 3.2.2 Kafka Topics

| Topic | Publisher | Consumer | Event Schema |
|-------|-----------|----------|--------------|
| `task-assignment-events` | Assignment Service | Labeling, Notification | BatchClaimed, BatchLocked, BatchSubmitted |
| `prelabeling-events` | Prelabeling Service | Assignment Service | PrelabelCompleted |
| `user-profile-events` | User Profile Service | Assignment Service | SkillVerified, RatingUpdated, LabelerCreated |

#### 3.2.3 Transactional Outbox Pattern

**File:** `infrastructure/messaging/outbox_relay.py`

```python
class OutboxRelay:
    """
    Polls outbox table and publishes events to Kafka.
    Ensures exactly-once semantics for domain events.
    """
    
    def __init__(self, db_session, kafka_producer):
        self._db = db_session
        self._producer = kafka_producer
    
    async def relay_pending_events(self, batch_size: int = 100) -> int:
        """
        1. SELECT unpublished events (with FOR UPDATE SKIP LOCKED)
        2. Publish to Kafka
        3. Mark as published
        """
        pass
```

#### 3.2.4 Redis Lock Manager

**File:** `infrastructure/cache/redis_lock_manager.py`

```python
class RedisLockManager:
    """
    Uses Redis for lock management with automatic expiry via TTL.
    Subscribes to keyspace notifications for immediate unlock.
    """
    
    def __init__(self, redis_client):
        self._redis = redis_client
    
    async def set_lock(self, batch_id: UUID, labeler_id: UUID, ttl_seconds: int) -> bool:
        """
        SET batch_lock:{batch_id} {labeler_id} EX {ttl_seconds} NX
        Returns True if lock acquired.
        """
        key = f"batch_lock:{batch_id}"
        return await self._redis.set(key, str(labeler_id), ex=ttl_seconds, nx=True)
    
    async def subscribe_to_expirations(self, callback):
        """
        Subscribe to __keyevent@0__:expired channel.
        When a lock expires, trigger batch requeue.
        """
        pubsub = self._redis.pubsub()
        await pubsub.psubscribe("__keyevent@0__:expired")
        
        async for message in pubsub.listen():
            if message["type"] == "pmessage":
                key = message["data"].decode()
                if key.startswith("batch_lock:"):
                    batch_id = UUID(key.split(":")[1])
                    await callback(batch_id)
```

---

### Phase 3: Application Layer (Tuần 3)

#### 3.3.1 Commands (Revised)

| Command | Handler | Mô tả | Thay đổi v0.2 |
|---------|---------|-------|---------------|
| `CreateBatchCommand` | Từ PrelabelCompleted event | Tạo batch mới | + Idempotency check |
| `ClaimBatchCommand` | Pool-based claim | Labeler claim batch | **Renamed** từ Assign |
| `LockBatchCommand` | Khi labeler bắt đầu | Lock batch | + Redis lock |
| `UnlockBatchCommand` | Timeout hoặc manual | Unlock và requeue | + Checkpoint save |
| `SubmitBatchCommand` | Khi labeling xong | Submit để QA | + Partial payment |
| `SyncLabelerProfileCommand` | Từ UserProfile events | Sync local cache | **NEW** |

#### 3.3.2 Queries (Revised)

| Query | Response | Mô tả | Thay đổi v0.2 |
|-------|----------|-------|---------------|
| `GetBatchQuery` | BatchDTO | Lấy thông tin batch | - |
| `SearchAvailableBatchesQuery` | List[BatchDTO] | Pool: Batch phù hợp với labeler | **NEW** (thay SearchQueue) |
| `GetLabelerBatchesQuery` | List[BatchDTO] | Batch đang được claim | - |

#### 3.3.3 Event Handlers (Revised)

**File:** `application/event_handlers/labeler_profile_handler.py`

```python
class LabelerProfileEventHandler:
    """
    Handles events from User Profile Service to maintain local cache.
    Achieves service autonomy - no sync REST calls needed.
    """
    
    async def handle_skill_verified(self, event: SkillVerified) -> None:
        profile = await self._repo.get(event.labeler_id)
        if profile:
            profile.update_from_event(event)
        else:
            profile = LabelerProfile.create_from_event(event)
        await self._repo.save(profile)
    
    async def handle_rating_updated(self, event: RatingUpdated) -> None:
        profile = await self._repo.get(event.labeler_id)
        if profile:
            profile.update_from_event(event)
            await self._repo.save(profile)
```

---

### Phase 4: API Layer (Tuần 3-4)

#### 3.4.1 REST Endpoints (Revised)

```yaml
# Pool-based Batch Discovery
GET    /v1/pool                          # Batches available for current labeler
GET    /v1/pool?skills=asr,nlp           # Filter by required skills

# Batch Operations
GET    /v1/batches/{batch_id}            # Lấy thông tin batch
POST   /v1/batches/{batch_id}/claim      # [RENAMED] Claim batch từ pool
POST   /v1/batches/{batch_id}/lock       # Lock batch khi bắt đầu làm
POST   /v1/batches/{batch_id}/unlock     # Unlock/abandon batch
POST   /v1/batches/{batch_id}/submit     # Submit batch
PATCH  /v1/batches/{batch_id}/progress   # [NEW] Update checkpoint

# Labeler
GET    /v1/labelers/{labeler_id}/batches # Batch đang claim

# Health
GET    /health
GET    /health/ready
```

---

### Phase 5: Scheduler Jobs (Tuần 4)

| Job | Schedule | Mô tả | Thay đổi v0.2 |
|-----|----------|-------|---------------|
| `LockExpiryJob` | Every 5 minutes | **Safety net** - Quét sót Redis failures | Giảm tần suất (từ 1 phút) |
| `DeadlineCheckJob` | Every 5 minutes | Đánh dấu batch quá deadline | - |
| `OutboxRelayJob` | Every 10 seconds | Publish events từ outbox | **NEW** |

---

## 4. Integration Contracts

### 4.1 Events Consumed

| Event | Source | Handler | Thay đổi v0.2 |
|-------|--------|---------|---------------|
| `PrelabelCompleted` | Prelabeling | Tạo Batch mới | + Idempotency |
| `SkillVerified` | User Profile | **Sync local cache** | Local replication |
| `RatingUpdated` | User Profile | **Sync local cache** | Local replication |
| `LabelerCreated` | User Profile | **Create local profile** | **NEW** |

### 4.2 Events Published

| Event | Trigger | Consumers | Thay đổi v0.2 |
|-------|---------|-----------|---------------|
| `BatchCreated` | Batch tạo xong | Notification | Via Outbox |
| `BatchClaimed` | Claim thành công | Labeling Context | **Renamed** từ Assigned |
| `BatchLocked` | Labeler bắt đầu làm | Monitoring | Via Outbox |
| `BatchUnlocked` | Hết TTL / manual | Monitoring | + Progress % |
| `BatchExpired` | Quá deadline | Quality (escalate) | Via Outbox |

---

## 5. Configuration

### 5.1 Environment Variables (Revised)

```env
# Database
DATABASE_URL=postgresql://user:pass@host:5432/assignment

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
KAFKA_CONSUMER_GROUP=assignment-service

# Redis (expanded role)
REDIS_URL=redis://redis:6379/0
REDIS_KEYSPACE_NOTIFICATIONS=Ex  # Enable expiry notifications

# [REMOVED] User Profile Service URL - No longer needed

# Assignment Config
DEFAULT_LOCK_TTL_HOURS=4
LOCK_TTL_PREMIUM_HOURS=6
MAX_BATCHES_PER_LABELER=5

# Outbox
OUTBOX_RELAY_INTERVAL_SECONDS=10
OUTBOX_BATCH_SIZE=100

# Pricing
BASE_RATE_PER_MINUTE_USD=0.30
PARTIAL_COMPLETION_PENALTY=0.1   # 10% penalty for abandoned work
```

---

## 6. Verification Plan

### 6.1 Unit Tests

| Test File | Coverage | Thay đổi v0.2 |
|-----------|----------|---------------|
| `test_batch_aggregate.py` | Invariants, state transitions, events | + Claim, Checkpoint |
| `test_labeler_profile.py` | Skill matching, event sync | **NEW** |
| `test_priority_calculator.py` | Priority calculation formula | - |
| `test_routing_engine.py` | Pool filtering logic | **Revised** |
| `test_pricing_calculator.py` | Earning amount, partial payment | + Partial |

### 6.2 Integration Tests

| Test File | Coverage | Thay đổi v0.2 |
|-----------|----------|---------------|
| `test_batch_repository.py` | CRUD operations, optimistic locking | + Idempotency |
| `test_kafka_integration.py` | Event publish/consume | + Outbox relay |
| `test_redis_lock.py` | Lock acquire/release, expiry | **NEW** |
| `test_labeler_sync.py` | Event-driven profile sync | **NEW** |

### 6.3 Manual Verification

1. **Test Pool-based Claim:**
   - Tạo batch với required skills = ["asr"]
   - Labeler với skill "asr" GET /pool -> thấy batch
   - Labeler không có skill "asr" GET /pool -> không thấy batch
   - Labeler 1 claim -> success; Labeler 2 claim cùng batch -> 409 Conflict

2. **Test Lock Expiry (Redis):**
   - Claim batch và lock với TTL 10 giây (test mode)
   - Đợi 10 giây
   - Verify batch tự động requeue via Redis keyspace notification

3. **Test Checkpoint:**
   - Claim batch với 10 tasks
   - Complete 5 tasks, update progress
   - Unlock batch
   - Re-claim batch -> verify `completed_task_count = 5`

4. **Test Transactional Outbox:**
   - Claim batch
   - Verify event trong bảng `outbox`
   - Verify outbox relay đẩy sang Kafka
   - Verify `published_at` được cập nhật

---

## 7. Milestones & Timeline

| Phase | Nội dung | Ước tính | Thay đổi v0.2 |
|-------|----------|----------|---------------|
| Phase 1 | Domain Layer | 5 ngày | + LabelerProfile entity |
| Phase 2 | Infrastructure Layer | 6 ngày | + Outbox, Redis Lock |
| Phase 3 | Application Layer | 4 ngày | + Profile sync handler |
| Phase 4 | API Layer | 3 ngày | + Pool endpoints |
| Phase 5 | Scheduler + Testing | 4 ngày | + Outbox relay tests |
| **Tổng** | | **~4.5 tuần** | +2 ngày |

---

## 8. Risks & Mitigations (Revised)

| Risk | Impact | Mitigation | Thay đổi v0.2 |
|------|--------|------------|---------------|
| Race condition trong claim | High | Optimistic locking + DB constraint `uq_batch_assignment` | Pool-based reduces contention |
| ~~User Profile Service không khả dụng~~ | ~~High~~ | ~~Circuit breaker~~ | **ELIMINATED** - Local cache |
| Kafka message loss | Medium | Transactional Outbox guarantees delivery | **IMPROVED** |
| Redis failure | Medium | Safety net scheduler job + Primary/Replica | **NEW** |
| Labeler profile stale data | Low | `last_synced_at` + periodic full sync | **NEW** |
| Lock không được giải phóng | Medium | Redis TTL + Safety net job | **IMPROVED** |

---

## 9. Phụ Thuộc (Dependencies) (Revised)

### 9.1 Internal Services

| Service | Integration Type | Purpose | Thay đổi v0.2 |
|---------|-----------------|---------|---------------|
| ~~User Profile~~ | ~~REST (sync)~~ | ~~Labeler search~~ | **REMOVED** |
| User Profile | **Kafka (async)** | Labeler profile sync | **Event-driven** |
| Prelabeling | Kafka (async) | Trigger batch creation | - |
| Labeling | Kafka (async) | Notify batch claimed | - |
| Notification | Kafka (async) | Notify labelers of new batches | Pool notification |

### 9.2 External Dependencies

| Dependency | Version | Purpose | Thay đổi v0.2 |
|------------|---------|---------|---------------|
| Python | 3.11+ | Runtime | - |
| FastAPI | 0.109+ | Web framework | - |
| SQLAlchemy | 2.0+ | ORM | - |
| Alembic | 1.13+ | Migrations | - |
| confluent-kafka | 2.3+ | Kafka client | - |
| Redis | 7.0+ | Locks, cache, keyspace notifications | **Expanded role** |
| Pydantic | 2.5+ | Validation | - |
| pytest | 8.0+ | Testing | - |

---

## 10. Tài Liệu Liên Quan

- [Database Schema](./DATABASE_SCHEMA.md) *(sẽ tạo)*
- [API Specification](./API_SPEC.md) *(sẽ tạo)*
- [Event Catalog](./EVENT_CATALOG.md) *(sẽ tạo)*
- [Runbook](./RUNBOOK.md) *(sẽ tạo)*
- [Plan Review v1.0](./plan_review_1.md) - Critique dẫn đến phiên bản này
