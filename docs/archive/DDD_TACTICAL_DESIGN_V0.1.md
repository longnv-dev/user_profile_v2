
# Tài Liệu Mô Tả Kiến Trúc: Thiết Kế Tactical ADLP (Chi Tiết Hoàn Chỉnh)

**ID Tài Liệu:** ADLP-ARCH-TACTICAL-005
**Phiên Bản:** 2.0
**Ngày:** 21 Tháng 12 Năm 2025
**Trạng Thái:** Đã Phê Duyệt Để Triển Khai
**Tác Giả:** Nhóm Kiến Trúc
**Tuân Thủ:** ISO/IEC/IEEE 42010:2011 (Kỹ thuật hệ thống và phần mềm — Mô tả kiến trúc)
**Khung Kiến Trúc:** Domain-Driven Design (DDD) Tactical Patterns kết hợp tích hợp Event-Driven

## 1. Giới Thiệu

### 1.1 Mục Đích

Tài liệu này mô tả **thiết kế tactical** của Nền Tảng Gán Nhãn Dữ Liệu AI (ADLP) – một hệ thống phần mềm chuyên sâu quản lý quy trình nhập liệu, prelabeling bằng AI, gán nhiệm vụ cho labeler, đảm bảo chất lượng và các hoạt động tài chính trong quy trình annotation dữ liệu.

Kiến trúc áp dụng các nguyên tắc **Domain-Driven Design (DDD)** để mô hình hóa các domain phức tạp, đảm bảo phù hợp với năng lực kinh doanh, khả năng bảo trì và mở rộng trong môi trường production.

Tài liệu tập trung giải quyết các mối quan tâm của các bên liên quan như tính khả thi triển khai, khả năng mở rộng, độ tin cậy, khả năng audit và tuân thủ các tiêu chuẩn production-ready (quản lý schema event, tương thích ngược).

### 1.2 Phạm Vi

Tài liệu tập trung vào **Tactical Design Viewpoint** của hệ thống ADLP, chi tiết các Bounded Context, Aggregate, Entity, Value Object, Domain Service, Repository, Domain Event và tích hợp cross-context qua event choreography.

Các khía cạnh strategic (Context Map, Subdomain classification) được tham chiếu từ tài liệu Strategic Design nhưng không mô tả chi tiết ở đây.

### 1.3 Các Bên Liên Quan Và Mối Quan Tâm

| Bên Liên Quan        | Mối Quan Tâm Chính                                               |
| ---------------------- | ------------------------------------------------------------------- |
| Nhóm Phát Triển     | Ranh giới rõ ràng, pattern dễ triển khai, điểm tích hợp    |
| Kiến Trúc Sư        | Tuân thủ best practices DDD, khả năng mở rộng, bảo trì      |
| Chuyên Gia Domain     | Mô hình phản ánh chính xác quy trình nghiệp vụ             |
| Vận Hành/DevOps      | Production-ready: độ tin cậy event, schema evolution, monitoring |
| Nhóm Tuân Thủ/Audit | Khả năng audit qua Domain Event và tiềm năng Event Sourcing    |

### 1.4 Tài Liệu Tham Chiếu

- Eric Evans, *Domain-Driven Design: Tackling Complexity in the Heart of Software* (2003)
- Vaughn Vernon, *Implementing Domain-Driven Design* (2013)
- ISO/IEC/IEEE 42010:2011
- Tài Liệu Strategic Design ADLP (Phiên bản 0.2, ngày 20/12/2025)

### 1.5 Lý do thiết kế (tóm tắt)

Thiết kế tactical chọn Aggregate Root làm ranh giới transaction để bảo vệ invariants cốt lõi (tài chính, chất lượng, routing). Tích hợp event-driven giúp các Bounded Context độc lập triển khai, giảm coupling và tránh nghẽn đồng bộ trong production. Các Domain Service được dùng cho logic phức tạp hoặc cross-aggregate mà không làm anemic model.

### 1.6 Decision Log (Draft)

- Event-driven được ưu tiên cho các luồng core để giảm coupling giữa teams.
- Các aggregate trọng yếu (Wallet, Batch, QualityEvaluation) chịu trách nhiệm invariants và auditability.

## 2. Viewpoint Kiến Trúc: Tactical DDD Blueprint

Viewpoint này định nghĩa quy ước mô tả từng Bounded Context theo tactical DDD patterns.

Đối với mỗi Bounded Context:

- **Mô tả**: Mục đích kinh doanh
- **Aggregate Root**
- **Các Entity và Value Object chính**
- **Domain Service**
- **Repository**
- **Core Command** (được gọi qua Application Service)
- **Domain Event** (được publish khi có thay đổi trạng thái kinh doanh quan trọng)
- **Tích Hợp** (Event Publish/Consume)

## 3. Các Bounded Context (Tactical Blueprint)

### 3.1 Identity & Access Context

**Mô tả**: Quản lý xác thực, phân quyền và session người dùng với chính sách RBAC.

- **Aggregate Root**: `User`
- **Entity/Value Object chính**: `Credential` (Entity), `Session` (Entity), `Role` (VO), `Permission` (VO)
- **Domain Service**: `AuthPolicyService` (thực thi RBAC và chính sách đăng nhập)
- **Repository**: `UserRepository`, `SessionRepository`
- **Core Command**: `RegisterUser`, `VerifyEmail`, `Login`, `RefreshToken`, `ResetPassword`, `RevokeSession`
- **Domain Event**:
  - `UserRegistered` (kích hoạt gửi email xác thực)
  - `EmailVerified` (kích hoạt tài khoản)
  - `UserAuthenticated` (audit log)
  - `SessionRevoked` (cưỡng chế logout)
- **Tích Hợp**:
  - Publishes: `UserRegistered`
  - Consumes: Không có

### 3.2 User Profile Context

**Mô tả**: Quản lý hồ sơ labeler/consumer, kỹ năng, chứng chỉ và đánh giá hiệu suất.

- **Aggregate Root**: `Labeler`
- **Entity/Value Object chính**: `Profile` (Entity), `Rating` (Entity với lịch sử), `Certification` (Entity), `Skill` (VO), `Preference` (VO)
- **Domain Service**: `RatingCalculator` (tính điểm Elo)
- **Repository**: `LabelerRepository`, `CertificationRepository`
- **Core Command**: `CreateProfile`, `UpdateProfile`, `AddSkill`, `VerifySkill`, `UpdateRating`
- **Domain Event**:
  - `ProfileCreated`
  - `SkillVerified` (quan trọng cho routing)
  - `RatingUpdated` (ảnh hưởng ưu tiên phân công)
- **Tích Hợp**:
  - Publishes: `SkillVerified`, `RatingUpdated`
  - Consumes: `UserRegistered` (từ Identity & Access), `BatchAccepted` (từ Quality Assurance)

### 3.3 Wallet & Payment Context

**Mô tả**: Quản lý giao dịch tài chính, payout và tuân thủ quy định.

- **Aggregate Root**: `Wallet`
- **Entity/Value Object chính**: `Transaction` (Entity), `WithdrawalRequest` (Entity), `Invoice` (Entity), `Money` (VO)
- **Domain Service**: `PayoutService` (tích hợp nhà cung cấp thanh toán qua ACL)
- **Repository**: `WalletRepository`, `TransactionRepository`
- **Core Command**: `CreditEarning`, `ApplyPenalty`, `RequestWithdrawal`, `ApproveWithdrawal`, `GenerateInvoice`
- **Domain Event**:
  - `EarningCredited` (pending)
  - `WalletCredited` (BatchAccepted)
  - `WithdrawalRequested`
  - `WithdrawalApproved`
  - `WithdrawalRejected`
  - `InvoiceGenerated`
- **Tích Hợp**:
  - Publishes: `EarningCredited`, `WalletCredited`, `WithdrawalRequested`, `WithdrawalApproved`, `WithdrawalRejected`, `InvoiceGenerated`
  - Consumes: `BatchSubmitted` (từ Labeling), `BatchAccepted` (từ Quality Assurance), `BatchRejected` (từ Quality Assurance)

### 3.4 Data Ingestion Context

**Mô tả**: Thu thập và chuẩn hóa dữ liệu thô.

- **Aggregate Root**: `DataItem`
- **Entity/Value Object chính**: `AudioFile`/`ImageFile`/`TextFile` (Entity), `Metadata` (VO), `ValidationResult` (VO), `NormalizationSpec` (VO)
- **Domain Service**: `DeduplicationService` (hash-based), `NormalizationService` (chuyển đổi định dạng)
- **Repository**: `DataItemRepository`
- **Core Command**: `UploadDataItem`, `ValidateDataItem`, `NormalizeDataItem`, `RejectDuplicate`
- **Domain Event**:
  - `DataItemUploaded`
  - `DataItemValidated`
  - `DataItemNormalized` (kích hoạt prelabeling)
  - `DataItemRejected`
- **Tích Hợp**:
  - Publishes: `DataItemNormalized`
  - Consumes: Không có

### 3.5 Prelabeling Context

**Mô tả**: Gán nhãn tự động bằng mô hình AI.

- **Aggregate Root**: `PrelabelJob`
- **Entity/Value Object chính**: `Model` (Entity), `Segment` (Entity), `Prediction` (VO), `InferenceResult` (VO)
- **Domain Service**: `ModelRouter` (chọn mô hình), `InferenceOrchestrator`
- **Repository**: `PrelabelJobRepository`, `ModelRepository`
- **Core Command**: `CreatePrelabelJob`, `RouteModel`, `RunInference`, `PersistPrelabel`
- **Domain Event**:
  - `PrelabelJobCreated`
  - `InferenceCompleted`
  - `PrelabelCompleted` (kích hoạt tạo batch)
- **Tích Hợp**:
  - Publishes: `PrelabelCompleted`
  - Consumes: `DataItemNormalized`

### 3.6 Task Assignment Context (Core Domain)

**Mô tả**: Phân phối nhiệm vụ thông minh dựa trên kỹ năng, ưu tiên và thuật toán routing.

- **Aggregate Root**: `Batch`
- **Entity/Value Object chính**: `Assignment` (Entity), `Task` (Entity), `Queue` (Entity), `RoutingRule` (VO), `Priority` (VO)
- **Domain Service**: `RoutingEngine` (thuật toán matching), `PriorityCalculator`
- **Repository**: `BatchRepository`, `AssignmentRepository`
- **Core Command**: `CreateBatch`, `CalculatePriority`, `AssignBatch`, `LockBatch`, `ReleaseBatch`, `AutoReassign`
- **Domain Event**:
  - `BatchCreated`
  - `BatchAssigned` (thông báo UI labeler)
  - `BatchLocked`
  - `BatchUnlocked` (khi hết TTL)
  - `BatchExpired`
- **Tích Hợp**:
  - Publishes: `BatchAssigned`
  - Consumes: `PrelabelCompleted`, `SkillVerified`

### 3.7 Labeling Context

**Mô tả**: Không gian làm việc gán nhãn thủ công cho labeler.

- **Aggregate Root**: `LabelingSession`
- **Entity/Value Object chính**: `Transcript` (Entity với versioning), `Edit` (VO), `Flag` (Entity)
- **Domain Service**: `TranscriptVersioningService` (quản lý lịch sử phiên bản)
- **Repository**: `LabelingSessionRepository`
- **Core Command**: `StartSession`, `SaveTranscript`, `Autosave`, `SubmitBatch`, `FlagIssue`
- **Domain Event**:
  - `SessionStarted`
  - `TranscriptSaved`
  - `BatchSubmitted` (kích hoạt đánh giá chất lượng)
  - `IssueFlagged`
- **Tích Hợp**:
  - Publishes: `BatchSubmitted`, `IssueFlagged`
  - Consumes: `BatchAssigned`

### 3.8 Quality Assurance Context (Core Domain)

**Mô tả**: Đánh giá chất lượng gán nhãn và phát hiện anomaly/bias.

- **Aggregate Root**: `QualityEvaluation`
- **Entity/Value Object chính**: `QualityScore` (VO), `Review` (Entity), `BiasReport` (Entity), `Anomaly` (VO)
- **Domain Service**: `QualityScoringService` (tính WER/Agreement), `BiasAnalysisService`
- **Repository**: `QualityEvaluationRepository`
- **Core Command**: `EvaluateQuality`, `CalculateWER`, `DetectAnomaly`, `RunBiasCheck`, `EscalateReview`
- **Domain Event**:
  - `QualityEvaluated`
  - `BatchAccepted` (quyết định payout và export)
  - `BatchRejected`
  - `ReviewRequired`
  - `BiasDetected`
- **Tích Hợp**:
  - Publishes: `BatchAccepted`, `BatchRejected`, `ReviewRequired`, `BiasDetected`, `QualityEvaluated`
  - Consumes: `BatchSubmitted`, `IssueFlagged`, `BatchExpired`, `ExportCreated`

### 3.9 Dataset Export Context

**Mô tả**: Đóng gói và phân phối dataset đã được duyệt chất lượng.

- **Aggregate Root**: `Dataset`
- **Entity/Value Object chính**: `Export` (Entity), `Version` (VO), `License` (VO), `DownloadToken` (VO)
- **Domain Service**: `ExportPackagingService` (chuyển đổi/đóng gói định dạng)
- **Repository**: `DatasetRepository`, `ExportRepository`
- **Core Command**: `CreateDataset`, `CreateExport`, `GenerateSignedUrl`, `RecordDownload`
- **Domain Event**:
  - `ExportCreated`
  - `SignedUrlGenerated`
- **Tích Hợp**:
  - Publishes: `ExportCreated`
  - Consumes: `BatchAccepted`

## 4. Tích Hợp Cross-Context (Event Choreography)

Tích hợp theo mô hình asynchronous event-driven để đảm bảo loose coupling.

Các luồng chính:

1. Ingestion → Prelabeling: `DataItemNormalized` → Tạo `PrelabelJob`
2. Prelabeling → Assignment: `PrelabelCompleted` → Tạo `Batch` và tính ưu tiên
3. User Profile → Assignment: `SkillVerified` → Cập nhật quy tắc routing
4. Assignment → Labeling: `BatchAssigned` → Khởi tạo `LabelingSession`
5. Labeling → Quality: `BatchSubmitted` → Thực thi đánh giá chất lượng
6. Labeling → Wallet: `BatchSubmitted` → ghi pending earning
7. Quality → Wallet/Profile/Export: `BatchAccepted`/`BatchRejected` → finalize earning, cập nhật rating, đánh dấu exportable
8. Export → Quality: `ExportCreated` → chạy bias analysis theo dataset version

## 5. Yêu Cầu Production-Ready Cho Domain Event

Để đảm bảo độ tin cậy, audit và khả năng phát triển trong production:

1. **Chuẩn Event Envelope**:

   ```json
   {
     "event_id": "UUID",
     "event_type": "e.g., BatchSubmitted",
     "aggregate_type": "Batch",
     "aggregate_id": "batch_123",
     "version": 1,
     "timestamp": "ISO-8601",
     "correlation_id": "UUID",
     "causation_id": "UUID",
     "payload": { /* Dữ liệu nghiệp vụ */ },
     "metadata": { /* Optional */ }
   }
   ```
2. **Quản Lý Schema**: Sử dụng Confluent Schema Registry (hoặc tương đương) với Avro/JSON Schema. Thực thi quy tắc backward/forward compatibility.
3. **Event Store**: Lưu trữ toàn bộ lịch sử event để phục vụ Event Sourcing tiềm năng, replay và audit.
4. **Đảm Bảo Giao Nhận**: At-least-once với consumer idempotent; exactly-once cho các event quan trọng (tài chính).
5. **Giám Sát**: Theo dõi event lag, dead-letter queue, vi phạm schema compatibility.

Tài liệu này cung cấp nền tảng enterprise-grade, tuân thủ ISO và phù hợp hoàn toàn với Strategic Design ADLP để triển khai hệ thống theo tactical DDD patterns.
