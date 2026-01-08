# Tài Liệu Thiết Kế Tactical Chi Tiết: Task Assignment Context

**ID Tài Liệu:** ADLP-ARCH-TACTICAL-TA-001
**Phiên Bản:** 1.3
**Ngày:** 28 Tháng 12 Năm 2025
**Trạng Thái:** Approved
**Tác Giả:** Nhóm Workflow
**Bounded Context:** Task Assignment (Core Domain)
**Tuân Thủ:** ISO/IEC/IEEE 42010:2011, DDD Tactical Patterns, Enterprise Governance Standards (Section 10.5.2)

## 1. Giới Thiệu

### 1.1 Mục Đích

Tài liệu này mô tả chi tiết thiết kế tactical của **Task Assignment Context** – một trong hai Core Domain quan trọng nhất của ADLP. Context chịu trách nhiệm tạo batch, tính toán ưu tiên, routing thông minh dựa trên kỹ năng và rating của labeler, quản lý lock/unlock và tự động reassign khi hết hạn.

Mục tiêu là cung cấp hướng dẫn triển khai đầy đủ, đảm bảo tính nhất quán cao, hiệu suất tốt và khả năng mở rộng trong môi trường production với khối lượng lớn (hàng trăm nghìn segment/tuần).

### 1.2 Phạm Vi

- Aggregate chi tiết với invariants và business rules phức tạp
- Entity & Value Object schema
- Domain Service chi tiết (RoutingEngine, PriorityCalculator)
- Repository interfaces
- Domain Event schema mẫu
- Integration contracts (synchronous với User Profile, asynchronous với Prelabeling và Labeling)

### 1.3 Ubiquitous Language (từ Strategic Design)

- **Batch**: Nhóm các segment cùng được gán nhãn bởi một labeler
- **Task**: Một segment riêng lẻ trong batch
- **Assignment**: Liên kết giữa batch và labeler
- **Queue**: Danh sách batch chờ được assign, sắp xếp theo priority
- **Priority**: Điểm ưu tiên dựa trên tier, deadline, difficulty và confidence
- **Lock**: Đặt tạm thời batch cho labeler (TTL thường 2-4 giờ)
- **Accept Window**: Khoảng thời gian ngắn để labeler xác nhận nhận batch (mặc định 3 phút, cấu hình được)
- **Offer Fan-out (N)**: Số labeler nhận đề nghị cùng lúc (mặc định 3, cấu hình được)
- **Routing**: Thuật toán matching batch với labeler phù hợp nhất
- **Deadline**: Thời hạn hoàn thành batch

### 1.4 Lý do thiết kế

Task Assignment là Core Domain vì quyết định trực tiếp throughput và SLA. Aggregate `Batch` gom assignment/lock/priority để tránh race conditions (một batch bị assign cho nhiều labeler). Event `BatchAssigned` và `BatchLocked` tách rời UI/Labeling khỏi logic routing, giúp hệ thống mở rộng và xử lý concurrency an toàn.

### 1.5 Decision Log

- Dùng Aggregate `Batch` để khóa race conditions trong assign/lock.
- Tính earning_amount tại Task Assignment để Wallet chỉ cần đọc read model khi batch submitted.
- **v1.3**: RequeueBatch reset status về QUEUED (thay vì REWORK) để batch xuất hiện lại trong pool. REWORK status chỉ dùng internal tracking hoặc removed.
- **v1.3**: Cleanup bảng `batch_eligible_labelers` ngay khi batch hoàn thành (SUBMITTED/EXPIRED) để tránh bảng phình to.

## 2. Aggregate Design

### 2.1 Aggregate Root: Batch

**Batch** là Aggregate Root duy nhất. Mọi thay đổi về assignment, lock, priority phải diễn ra trong boundary này để đảm bảo tính nhất quán transactional.

```
┌─────────────────────────────────────────────────────────────┐
│                       Batch (Aggregate Root)                │
├─────────────────────────────────────────────────────────────┤
│ + id: BatchId (UUID)                                        │
│ + name: string                                              │
│ + source_item_id: DataItemId                                │
│ + priority: Priority                                        │
│ + status: BatchStatus (queued | claimed | locked | submitted | expired) │
│ + deadline: Timestamp (optional)                            │
│ + difficulty: Difficulty (easy | medium | hard)             │
│ + quality_tier: QualityTier (basic | standard | premium)    │
│ + earning_amount: Money (expected)                          │
│ + rejection_count: int                                      │
│ + rejection_reason: string                                  │
│ + created_at: Timestamp                                     │
│ + assigned_at: Timestamp (nullable)                         │
│ + submitted_at: Timestamp (nullable)                        │
│ + tasks: List<Task>                                         │
│ + assignment: Assignment (nullable)                         │
├─────────────────────────────────────────────────────────────┤
│ + calculate_priority(): Priority                            │
│ + assign_to(labeler_id: UserId, locked_until: Timestamp): void │
│ + lock(duration_hours: int): void                           │
│ + unlock(reason: UnlockReason): void                        │
│ + expire(): void                                            │
│ + submit(): void                                            │
│ + requeue(reason: string): void                             │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Invariants (Business Rules bắt buộc luôn đúng)

1. Một batch chỉ được assign cho **duy nhất một labeler** tại một thời điểm.
2. Khi batch ở trạng thái **claimed** hoặc **locked**, không được assign lại cho labeler khác.
3. **Offer Fan-out**: gửi đề nghị đến top N labeler; ai accept trước thì được gán, các offer còn lại bị hủy.
4. **Accept Window** hết hạn nếu không ai accept, batch được unlock và requeue ngay.
5. **Lock** phải tự động expire sau TTL (mặc định 4 giờ, có thể config theo tier).
6. Không được submit batch nếu chưa được assign hoặc còn task chưa hoàn thành (kiểm tra từ Labeling Context).
7. **Priority** phải được recalculate mỗi khi có thay đổi về deadline, quality_tier, difficulty hoặc avg_confidence từ prelabel.
8. Batch chỉ được tạo từ các segment có confidence < threshold (đảm bảo cần human labeling).
9. earning_amount được tính một lần khi tạo batch và không thay đổi trong suốt vòng đời batch.

### 2.3 Các Entity & Value Object Chi Tiết

#### 2.3.1 Task (Entity)

```yaml
Task:
  id: UUID
  segment_id: UUID (từ Prelabeling)
  prelabel_text: string (nullable)
  confidence: decimal (0.0-1.0)
  start_time: decimal (seconds)
  end_time: decimal (seconds)
  status: TaskStatus (pending | in_progress | submitted)
```

#### 2.3.2 Assignment (Entity)

```yaml
Assignment:
  id: UUID
  labeler_id: UserId
  assigned_at: Timestamp
  locked_until: Timestamp (nullable)
  accepted_at: Timestamp (nullable)  # khi labeler accept batch trong accept window
```

#### 2.3.3 Priority (Value Object – immutable)

```yaml
Priority:
  score: integer (0-1000)
  tier_weight: integer (basic=10, standard=30, premium=60)
  deadline_urgency: integer (0-100, tính từ thời gian còn lại)
  difficulty_weight: integer (easy=10, medium=30, hard=50)
  confidence_penalty: integer (cao confidence → thấp priority)
  
  # Công thức mẫu (có thể tinh chỉnh):
  score = tier_weight * 0.5 + deadline_urgency * 0.3 + difficulty_weight * 0.15 + (100 - confidence_penalty) * 0.05
```

#### 2.3.4 RoutingRule (Value Object – dùng trong Domain Service)

```yaml
RoutingRule:
  required_skills: List<SkillRequirement>
  min_rating: integer
  max_active_batches_per_labeler: integer
  preferred_timezone_overlap: integer (hours)
```

## 3. Domain Services

### 3.1 PriorityCalculator (Domain Service)

- **Trách nhiệm**: Tính toán priority score dựa trên nhiều yếu tố.
- **Input**: Batch metadata, avg_confidence từ prelabel, deadline, tier.
- **Output**: Priority VO mới.

### 3.2 RoutingEngine (Domain Service – Core Logic)

- **Trách nhiệm**: Tìm danh sách labeler phù hợp nhất cho batch và điều phối **competitive offer**.
- **Quy trình**:
  1. Gọi synchronous API User Profile để search labeler có required skills + min_rating.
  2. Lọc theo max_active_batches và timezone overlap.
  3. Sắp xếp theo rating desc, active_batches asc, timezone match.
  4. Lưu kết quả vào bảng `batch_eligible_labelers` (Pre-routed).
- **Thuật toán matching**: Weighted scoring (skill match 40%, rating 30%, availability 20%, timezone 10%).

> **Update v1.3**: Không thực hiện Fan-out N=3 realtime nữa mà sử dụng pre-routing pool (ADR-002).

### 3.3 PricingCalculator (Domain Service)

- **Trách nhiệm**: Tính earning_amount dựa trên quality_tier, difficulty, duration, và pricing rule hiện hành.
- **Output**: Money (expected earning) được lưu vào Batch để Wallet dùng khi batch submitted.
- **Công thức đề xuất (draft)**:
  - Đầu vào: `duration_minutes`, `quality_tier`, `difficulty`
  - Bảng hệ số:
    - `quality_tier`: basic=1.0, standard=1.3, premium=1.7
    - `difficulty`: easy=1.0, medium=1.2, hard=1.5
  - Giá cơ bản: `base_rate_per_minute = 0.30 USD` (có thể cấu hình theo thị trường)
  - Công thức:
    ```
    earning_amount = duration_minutes * base_rate_per_minute
                     * tier_multiplier(quality_tier)
                     * difficulty_multiplier(difficulty)
    ```

## 4. Repository Interfaces

```python
interface BatchRepository:
  get_by_id(batch_id: UUID) → Batch | None
  get_by_status(status: BatchStatus, limit: int) → List[Batch]
  save(batch: Batch) → void
  find_expired_locks(current_time: Timestamp) → List[Batch]  # cho scheduler
  search_queue(priority_min: int, skills: List[Skill]) → List[Batch]

interface AssignmentRepository:
  get_active_by_labeler(labeler_id: UserId) → List<Assignment>
  count_active_batches(labeler_id: UserId) → int
```

## 5. Domain Events (Published)

| Event              | Trigger Khi                                    | Payload Chính                                        | Consumer Chính             |
| ------------------ | ---------------------------------------------- | ----------------------------------------------------- | --------------------------- |
| BatchCreated       | Từ PrelabelCompleted                          | batch_id, task_count, avg_confidence, required_skills | Queue, Notification         |
| PriorityCalculated | Khi tạo hoặc update metadata                 | batch_id, new_priority_score                          | Queue reordering            |
| BatchClaimed       | Assign thành công cho labeler                | batch_id, labeler_id, locked_until                    | Labeling Context (critical) |
| BatchLocked        | Labeler bắt đầu làm (autosave đầu tiên) | batch_id, locked_until                                | Monitoring                  |
| BatchUnlocked      | Hết TTL hoặc labeler bỏ batch               | batch_id, reason (timeout \| manual)                       | Monitoring                  |
| BatchExpired       | Deadline quá hạn mà chưa submit            | batch_id, deadline                                    | Quality (escalate)          |

## 6. Implementation Gotchas (v1.3)

### 6.1 Bảng `batch_eligible_labelers` cần Cleanup
Bảng pre-routing này sẽ phình to rất nhanh. Cần implement logic xóa dòng liên quan khi Batch đạt trạng thái **SUBMITTED** hoặc **EXPIRED**.

### 6.2 Idempotency cho UnlockBatch
Do Redis keyspace notification và Safety Net scheduler có thể chạy song song, logic unlock cần kiểm tra trạng thái trước khi update (`if batch.status != LOCKED: return`).

### 6.3 RequeueBatch resets status
Khi Quality Rejected, batch phải được set về trạng thái **QUEUED** (không phải REWORK) để có thể được query bởi Pool API (`WHERE status = 'QUEUED'`). Dùng `rejection_count` để tracking.

## 7. Integration Contracts

### 7.1 Synchronous (REST – Customer/Supplier với User Profile)

**API Search Labeler** (Task Assignment là Customer):

```yaml
GET /v1/labelers/available
Query:
  required_skills: array[string] (format "type:value:proficiency")
  min_rating: integer
  max_active_batches: integer
  preferred_timezone: string (optional)

Response:
  candidates:
    - labeler_id: uuid
      current_rating: integer
      active_batches: integer
      matching_skills_count: integer
      timezone_offset: integer
```

### 7.2 Asynchronous

- Consume:
  - `PrelabelCompleted` (từ Prelabeling) → tạo Batch mới
  - `SkillVerified`, `RatingUpdated` (từ User Profile) → recalculate routing (Logic mới: chỉ áp dụng cho batch mới, không reroute backlog)
- Publish: Các event ở bảng trên → Kafka topic `task-assignment-events`

## 8. Kết Luận

Tài liệu này cung cấp đầy đủ chi tiết tactical để nhóm Workflow triển khai microservice Task Assignment. Phiên bản v1.3 đã cập nhật các điểm tối ưu hóa về database index, lifecycle management và idempotency.
