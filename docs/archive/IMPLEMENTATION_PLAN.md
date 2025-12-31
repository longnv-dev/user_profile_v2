# Kế Hoạch Cài Đặt Assignment Service

**Phiên bản:** 1.0  
**Ngày tạo:** 28/12/2025  
**Bounded Context:** Task Assignment (Core Domain)  
**Tham chiếu tài liệu:**
- [DDD Strategic Design V0.2](file:///d:/anhng/sources/labeling-tools/design/docs/2.StrategicDesign/DDD_STRATEGIC_DESIGN_V0.2.md)
- [TaskAssignmentDetails](file:///d:/anhng/sources/labeling-tools/design/docs/3.TacticalDesign/TaskAssignmentDetails.md)
- [Project Brief](file:///d:/anhng/sources/labeling-tools/design/docs/archive/project_brief.md)

---

## 1. Tổng Quan

**Mục tiêu:** Xây dựng Assignment Service xử lý tạo batch, tính toán ưu tiên, routing thông minh dựa trên kỹ năng/rating labeler, quản lý lock/unlock và tự động reassign khi hết hạn.

**Tech Stack:**
- **Language:** Python 3.11+
- **Framework:** FastAPI
- **Database:** PostgreSQL (transactional data)
- **Message Broker:** Kafka (domain events)
- **Cache:** Redis (lock management, queue caching)
- **Container:** Docker với deployment trên AWS ECS Fargate

---

## 2. Cấu Trúc Thư Mục

```
services/assignment/
├── docs/
│   └── IMPLEMENTATION_PLAN.md          # Tài liệu này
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
│   │   │   │   └── batch.py            # Batch Aggregate Root
│   │   │   ├── entities/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── task.py             # Task Entity
│   │   │   │   └── assignment.py       # Assignment Entity
│   │   │   ├── value_objects/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── priority.py         # Priority VO
│   │   │   │   ├── routing_rule.py     # RoutingRule VO
│   │   │   │   ├── money.py            # Money VO
│   │   │   │   └── batch_status.py     # BatchStatus enum
│   │   │   ├── events/
│   │   │   │   ├── __init__.py
│   │   │   │   └── batch_events.py     # Domain events
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── priority_calculator.py
│   │   │   │   ├── routing_engine.py
│   │   │   │   └── pricing_calculator.py
│   │   │   └── exceptions.py           # Domain exceptions
│   │   │
│   │   ├── application/                # Application layer
│   │   │   ├── __init__.py
│   │   │   ├── commands/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── create_batch.py
│   │   │   │   ├── assign_batch.py
│   │   │   │   ├── lock_batch.py
│   │   │   │   ├── unlock_batch.py
│   │   │   │   └── submit_batch.py
│   │   │   ├── queries/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── get_batch.py
│   │   │   │   ├── search_queue.py
│   │   │   │   └── get_labeler_batches.py
│   │   │   ├── event_handlers/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── prelabel_completed_handler.py
│   │   │   │   └── skill_updated_handler.py
│   │   │   └── dtos.py                 # Data Transfer Objects
│   │   │
│   │   ├── infrastructure/             # Infrastructure layer
│   │   │   ├── __init__.py
│   │   │   ├── repositories/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── batch_repository.py
│   │   │   │   └── assignment_repository.py
│   │   │   ├── messaging/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── kafka_producer.py
│   │   │   │   └── kafka_consumer.py
│   │   │   ├── external/
│   │   │   │   ├── __init__.py
│   │   │   │   └── user_profile_client.py  # REST client for User Profile
│   │   │   ├── persistence/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py           # SQLAlchemy models
│   │   │   │   └── database.py         # DB connection
│   │   │   └── scheduler/
│   │   │       ├── __init__.py
│   │   │       └── lock_expiry_job.py  # Scheduled job for TTL
│   │   │
│   │   └── api/                        # API layer
│   │       ├── __init__.py
│   │       ├── v1/
│   │       │   ├── __init__.py
│   │       │   ├── routes/
│   │       │   │   ├── __init__.py
│   │       │   │   ├── batches.py
│   │       │   │   └── health.py
│   │       │   └── schemas.py          # Pydantic request/response
│   │       └── middleware.py
│   │
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── domain/
│   │   │   ├── test_batch_aggregate.py
│   │   │   ├── test_priority_calculator.py
│   │   │   ├── test_routing_engine.py
│   │   │   └── test_pricing_calculator.py
│   │   └── application/
│   │       └── test_commands.py
│   ├── integration/
│   │   ├── __init__.py
│   │   ├── test_batch_repository.py
│   │   └── test_kafka_integration.py
│   └── conftest.py                     # Pytest fixtures
│
├── alembic/                            # Database migrations
│   ├── versions/
│   └── env.py
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml                      # Poetry dependencies
├── alembic.ini
└── README.md
```

---

## 3. Chi Tiết Cài Đặt Theo Phase

### Phase 1: Domain Layer (Tuần 1)

#### 3.1.1 Aggregate Root: Batch

**File:** `src/assignment/domain/aggregates/batch.py`

```python
# Skeleton implementation
class Batch:
    """
    Aggregate Root - Batch
    Invariants:
    1. Một batch chỉ được assign cho duy nhất một labeler tại một thời điểm
    2. Lock phải tự động expire sau TTL (default 4h)
    3. Không được submit nếu chưa assign hoặc còn task chưa hoàn thành
    4. Priority được recalculate khi metadata thay đổi
    """
    
    def __init__(self, batch_id, name, source_item_id, tasks, quality_tier, difficulty):
        # Initialize with validation
        pass
    
    def calculate_priority(self) -> Priority:
        """Tính priority score dựa trên tier, deadline, difficulty, confidence"""
        pass
    
    def assign_to(self, labeler_id: UserId, locked_until: datetime) -> None:
        """Gán batch cho labeler với lock time"""
        # Validate: batch phải ở trạng thái queued
        # Emit: BatchAssigned event
        pass
    
    def lock(self, duration_hours: int) -> None:
        """Lock batch khi labeler bắt đầu làm"""
        # Emit: BatchLocked event
        pass
    
    def unlock(self, reason: UnlockReason) -> None:
        """Unlock batch (timeout hoặc manual)"""
        # Emit: BatchUnlocked event
        pass
    
    def expire(self) -> None:
        """Đánh dấu batch đã hết deadline"""
        # Emit: BatchExpired event
        pass
    
    def submit(self) -> None:
        """Submit batch sau khi labeling hoàn thành"""
        # Validate: assigned và tất cả tasks hoàn thành
        pass
    
    def requeue(self) -> None:
        """Đưa batch trở lại queue"""
        pass
```

#### 3.1.2 Value Objects

| Value Object | File | Mô tả |
|-------------|------|-------|
| `Priority` | `value_objects/priority.py` | Immutable, tính score theo công thức |
| `Money` | `value_objects/money.py` | Currency + amount, arithmetic operations |
| `RoutingRule` | `value_objects/routing_rule.py` | Required skills, min rating, max batches |
| `BatchStatus` | `value_objects/batch_status.py` | Enum: created, queued, assigned, locked, submitted, expired |

#### 3.1.3 Domain Services

| Service | File | Trách nhiệm |
|---------|------|-------------|
| `PriorityCalculator` | `services/priority_calculator.py` | Tính priority score |
| `RoutingEngine` | `services/routing_engine.py` | Match batch với labeler, fan-out offer |
| `PricingCalculator` | `services/pricing_calculator.py` | Tính earning_amount |

---

### Phase 2: Infrastructure Layer (Tuần 2)

#### 3.2.1 PostgreSQL Schema

```sql
-- Bảng batches
CREATE TABLE batches (
    id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    source_item_id UUID NOT NULL,
    priority_score INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(50) NOT NULL DEFAULT 'created',
    deadline TIMESTAMPTZ,
    difficulty VARCHAR(20) NOT NULL,
    quality_tier VARCHAR(20) NOT NULL,
    earning_amount DECIMAL(10,2) NOT NULL,
    earning_currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    assigned_at TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    version INTEGER NOT NULL DEFAULT 1,  -- Optimistic locking
    
    CONSTRAINT chk_status CHECK (status IN ('created', 'queued', 'assigned', 'locked', 'submitted', 'expired')),
    CONSTRAINT chk_difficulty CHECK (difficulty IN ('easy', 'medium', 'hard')),
    CONSTRAINT chk_quality_tier CHECK (quality_tier IN ('basic', 'standard', 'premium'))
);

-- Bảng tasks
CREATE TABLE tasks (
    id UUID PRIMARY KEY,
    batch_id UUID NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    segment_id UUID NOT NULL,
    prelabel_text TEXT,
    confidence DECIMAL(3,2) NOT NULL,
    start_time DECIMAL(10,3) NOT NULL,
    end_time DECIMAL(10,3) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    
    CONSTRAINT chk_task_status CHECK (status IN ('pending', 'in_progress', 'submitted'))
);

-- Bảng assignments
CREATE TABLE assignments (
    id UUID PRIMARY KEY,
    batch_id UUID NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    labeler_id UUID NOT NULL,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    locked_until TIMESTAMPTZ,
    accepted_at TIMESTAMPTZ,
    
    CONSTRAINT uq_batch_assignment UNIQUE (batch_id)  -- Một batch chỉ một assignment
);

-- Indexes cho query performance
CREATE INDEX idx_batches_status ON batches(status);
CREATE INDEX idx_batches_priority ON batches(priority_score DESC);
CREATE INDEX idx_batches_status_priority ON batches(status, priority_score DESC);
CREATE INDEX idx_assignments_labeler ON assignments(labeler_id);
CREATE INDEX idx_tasks_batch ON tasks(batch_id);
```

#### 3.2.2 Kafka Topics

| Topic | Publisher | Consumer | Event Schema |
|-------|-----------|----------|--------------|
| `task-assignment-events` | Assignment Service | Labeling, Notification | BatchCreated, BatchAssigned, BatchLocked, etc |
| `prelabeling-events` | Prelabeling Service | Assignment Service | PrelabelCompleted |
| `user-profile-events` | User Profile Service | Assignment Service | SkillVerified, RatingUpdated |

#### 3.2.3 External Client: User Profile

**File:** `infrastructure/external/user_profile_client.py`

```python
class UserProfileClient:
    """REST client để gọi User Profile Service"""
    
    async def search_available_labelers(
        self,
        required_skills: list[str],
        min_rating: int,
        max_active_batches: int,
        preferred_timezone: str | None = None
    ) -> list[LabelerCandidate]:
        """
        GET /v1/labelers/available
        Customer/Supplier pattern: Assignment là Customer
        """
        pass
```

---

### Phase 3: Application Layer (Tuần 3)

#### 3.3.1 Commands

| Command | Handler | Mô tả |
|---------|---------|-------|
| `CreateBatchCommand` | Từ PrelabelCompleted event | Tạo batch mới |
| `AssignBatchCommand` | RoutingEngine → assign | Gán batch cho labeler |
| `LockBatchCommand` | Khi labeler bắt đầu | Lock batch |
| `UnlockBatchCommand` | Timeout hoặc manual | Unlock và requeue |
| `SubmitBatchCommand` | Khi labeling xong | Submit để QA |

#### 3.3.2 Queries

| Query | Response | Mô tả |
|-------|----------|-------|
| `GetBatchQuery` | BatchDTO | Lấy thông tin batch |
| `SearchQueueQuery` | List[BatchDTO] | Tìm batch theo priority/skills |
| `GetLabelerBatchesQuery` | List[BatchDTO] | Batch đang được assign cho labeler |

---

### Phase 4: API Layer (Tuần 3-4)

#### 3.4.1 REST Endpoints

```yaml
# Batches
GET    /v1/batches/{batch_id}           # Lấy thông tin batch
GET    /v1/batches/queue                # Lấy queue theo priority
POST   /v1/batches/{batch_id}/accept    # Labeler accept batch
POST   /v1/batches/{batch_id}/lock      # Lock batch khi bắt đầu làm
POST   /v1/batches/{batch_id}/unlock    # Unlock/abandon batch
POST   /v1/batches/{batch_id}/submit    # Submit batch

# Labeler
GET    /v1/labelers/{labeler_id}/batches  # Batch đang assign

# Health
GET    /health                          # Health check
GET    /health/ready                    # Readiness check
```

---

### Phase 5: Scheduler Jobs (Tuần 4)

| Job | Schedule | Mô tả |
|-----|----------|-------|
| `LockExpiryJob` | Every 1 minute | Tìm expired locks và requeue |
| `DeadlineCheckJob` | Every 5 minutes | Đánh dấu batch quá deadline |

---

## 4. Integration Contracts

### 4.1 Events Consumed

| Event | Source | Handler |
|-------|--------|---------|
| `PrelabelCompleted` | Prelabeling | Tạo Batch mới |
| `SkillVerified` | User Profile | Recalculate routing |
| `RatingUpdated` | User Profile | Recalculate routing |

### 4.2 Events Published

| Event | Trigger | Consumers |
|-------|---------|-----------|
| `BatchCreated` | Batch tạo xong | Queue, Notification |
| `BatchAssigned` | Assign thành công | Labeling Context |
| `BatchLocked` | Labeler bắt đầu làm | Monitoring |
| `BatchUnlocked` | Hết TTL / manual | Monitoring |
| `BatchExpired` | Quá deadline | Quality (escalate) |

---

## 5. Configuration

### 5.1 Environment Variables

```env
# Database
DATABASE_URL=postgresql://user:pass@host:5432/assignment

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
KAFKA_CONSUMER_GROUP=assignment-service

# Redis
REDIS_URL=redis://redis:6379/0

# User Profile Service
USER_PROFILE_SERVICE_URL=http://user-profile:8000

# Assignment Config
OFFER_FANOUT_N=3                    # Số labeler nhận offer cùng lúc
ACCEPT_WINDOW_SECONDS=180           # 3 phút accept window
DEFAULT_LOCK_TTL_HOURS=4            # Lock TTL mặc định
LOCK_TTL_PREMIUM_HOURS=6            # Lock TTL cho premium tier

# Pricing
BASE_RATE_PER_MINUTE_USD=0.30
```

---

## 6. Verification Plan

### 6.1 Unit Tests

| Test File | Coverage |
|-----------|----------|
| `test_batch_aggregate.py` | Invariants, state transitions, events |
| `test_priority_calculator.py` | Priority calculation formula |
| `test_routing_engine.py` | Matching algorithm, fan-out logic |
| `test_pricing_calculator.py` | Earning amount calculation |

**Command chạy:**
```bash
cd services/assignment
poetry run pytest tests/unit -v --cov=src/assignment/domain
```

### 6.2 Integration Tests

| Test File | Coverage |
|-----------|----------|
| `test_batch_repository.py` | CRUD operations, optimistic locking |
| `test_kafka_integration.py` | Event publish/consume |

**Command chạy:**
```bash
cd services/assignment
docker-compose -f docker-compose.test.yml up -d
poetry run pytest tests/integration -v
```

### 6.3 API Tests

**Command chạy:**
```bash
cd services/assignment
poetry run pytest tests/api -v
```

### 6.4 Manual Verification

1. **Tạo batch thủ công:**
   - Publish message `PrelabelCompleted` vào Kafka
   - Verify batch được tạo trong DB với priority đúng

2. **Test routing:**
   - Setup labeler với skill/rating phù hợp
   - Verify batch được route đến labeler đúng

3. **Test lock expiry:**
   - Lock batch, đợi TTL hết hạn
   - Verify batch được requeue tự động

---

## 7. Milestones & Timeline

| Phase | Nội dung | Ước tính |
|-------|----------|----------|
| Phase 1 | Domain Layer | 5 ngày |
| Phase 2 | Infrastructure Layer | 5 ngày |
| Phase 3 | Application Layer | 4 ngày |
| Phase 4 | API Layer | 3 ngày |
| Phase 5 | Scheduler + Testing | 3 ngày |
| **Tổng** | | **~4 tuần** |

---

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Race condition trong assign | High | Optimistic locking + DB constraints |
| User Profile Service không khả dụng | High | Circuit breaker + fallback queue |
| Kafka message loss | Medium | At-least-once delivery + idempotency |
| Lock không được giải phóng | Medium | Scheduler job + monitoring alerts |

---

## 9. Phụ Thuộc (Dependencies)

### 9.1 Internal Services

| Service | Integration Type | Purpose |
|---------|-----------------|---------|
| User Profile | REST (sync) | Labeler search |
| Prelabeling | Kafka (async) | Trigger batch creation |
| Labeling | Kafka (async) | Notify batch assigned |
| Notification | Kafka (async) | Notify labelers |

### 9.2 External Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Runtime |
| FastAPI | 0.109+ | Web framework |
| SQLAlchemy | 2.0+ | ORM |
| Alembic | 1.13+ | Migrations |
| confluent-kafka | 2.3+ | Kafka client |
| Redis | 5.0+ | Caching/locks |
| Pydantic | 2.5+ | Validation |
| pytest | 8.0+ | Testing |

---

## 10. Tài Liệu Liên Quan

- [Database Schema](./DATABASE_SCHEMA.md) *(sẽ tạo)*
- [API Specification](./API_SPEC.md) *(sẽ tạo)*
- [Event Catalog](./EVENT_CATALOG.md) *(sẽ tạo)*
- [Runbook](./RUNBOOK.md) *(sẽ tạo)*
