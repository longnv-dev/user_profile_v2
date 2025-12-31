Dưới đây là phần phản biện (critique) chi tiết về **Kế Hoạch Cài Đặt Assignment Service v1.0**. Tài liệu này đã được tổ chức rất tốt theo chuẩn DDD và Microservices, nhưng vẫn tồn tại những rủi ro tiềm ẩn về hiệu năng, tính nhất quán dữ liệu và độ phức tạp khi vận hành thực tế.

---

### 1. Kiến Trúc & Tương Tác Hệ Thống (Architecture & Integration)

#### 🔴 Vấn đề 1: Tight Coupling với User Profile Service (High Risk)

* **Hiện trạng:** Trong `Phase 2 - 3.2.3` và `Phase 3`, bạn đang dùng `UserProfileClient` (REST Client) để "search available labelers" trong quá trình Routing.
* **Phản biện:** Việc gọi Synchronous (REST) sang User Profile Service mỗi khi cần routing là một **anti-pattern** trong Microservices.
* **Độ trễ (Latency):** Quá trình tính toán assignment sẽ bị chậm đi đáng kể do phải chờ network call.
* **Điểm chết (Single Point of Failure):** Nếu User Profile Service bị down hoặc chậm, toàn bộ Assignment Service sẽ bị tê liệt (Circuit Breaker chỉ giúp fail fast chứ không giúp hệ thống hoạt động tiếp).


* **Đề xuất:**
* Sử dụng mô hình **Data Replication** hoặc **Read Model**. Lắng nghe các event `SkillVerified`, `RatingUpdated` (đã có trong mục 4.1) để cập nhật một bảng local `labeler_profiles` (hoặc Redis cache) ngay trong Assignment Service.
* Khi routing, chỉ query dữ liệu local này. Service sẽ tự chủ hoàn toàn (Autonomous).



#### 🔴 Vấn đề 2: Chiến lược Fan-out Offer (3.1.3 & 5.1)

* **Hiện trạng:** Config `OFFER_FANOUT_N=3` (gửi offer cho 3 người cùng lúc).
* **Phản biện:** Chiến lược này gây ra trải nghiệm người dùng rất tệ (Race Condition về mặt UX).
* Nếu cả 3 labeler đều nhận được thông báo "Có việc mới" và bấm "Accept", chỉ 1 người được nhận (do database constraint `uq_batch_assignment`).
* 2 người còn lại sẽ nhận lỗi "Batch already assigned". Điều này gây ức chế cho labeler, tạo cảm giác hệ thống lỗi.


* **Đề xuất:**
* **Phương án 1 (Reservation):** Offer cho 1 người ưu tiên nhất -> chờ X phút -> nếu không accept thì offer người tiếp theo.
* **Phương án 2 (Pool):** Không push offer trực tiếp. Đẩy batch vào một "Pool" mà những người đủ skill mới thấy. Ai nhanh tay bấm trước thì được (First come first served). Thông báo chỉ mang tính chất "Có việc mới trên sàn".



---

### 2. Thiết Kế Cơ Sở Dữ Liệu (Database Schema)

#### 🟠 Vấn đề 3: Dư thừa dữ liệu trong bảng `tasks`

* **Hiện trạng:** Bảng `tasks` lưu `prelabel_text`, `segment_id`.
* **Phản biện:** Assignment Service có cần biết nội dung text (`prelabel_text`) không?
* **Bounded Context:** Nhiệm vụ của Assignment là "Giao việc". Việc lưu nội dung task thuộc về **Task Management/Core Service** hoặc **Labeling Service**.
* Việc sao chép `prelabel_text` sang đây gây dư thừa dữ liệu (Data Duplication) và khó đồng bộ nếu text gốc thay đổi.


* **Đề xuất:** Bảng `tasks` trong Assignment Service chỉ nên lưu metadata cần thiết cho việc tính toán effort/tiền lương: `task_id`, `batch_id`, `estimated_duration`. Nội dung task nên được Labeling Service lấy từ Core Service khi user mở giao diện làm bài.

#### 🟠 Vấn đề 4: Lock Logic & Scheduler (3.1.1 & Phase 5)

* **Hiện trạng:** Dùng `LockExpiryJob` chạy mỗi 1 phút để quét DB tìm batch hết hạn.
* **Phản biện:**
* **Độ trễ:** Batch có thể bị lock thêm tới 59 giây sau khi thực tế đã hết hạn.
* **Database Load:** Quét bảng `batches` (hoặc `assignments`) liên tục mỗi phút khi lượng dữ liệu lớn (triệu dòng) sẽ gây áp lực lên DB, đặc biệt nếu index không tối ưu.


* **Đề xuất:**
* Sử dụng **Redis Keyspace Notifications** hoặc **Delayed Message Queue** (như Kafka delayed topics hoặc tính năng của RabbitMQ/SQS). Khi gán batch, gửi một message "ExpireBatch" với delay time = TTL.
* Job chạy định kỳ chỉ đóng vai trò "Safety net" (quét sót) chứ không phải cơ chế chính.



---

### 3. Domain Logic & Aggregates

#### 🟡 Vấn đề 5: Batch Aggregate quá lớn

* **Hiện trạng:** Aggregate Root `Batch` chứa list `Task`.
* **Phản biện:** Nếu một Batch có kích thước lớn (ví dụ: 100-500 tasks - thường thấy trong data labeling), việc load toàn bộ object `Batch` + list `Task` lên memory chỉ để cập nhật trạng thái `locked` hoặc `assigned` là lãng phí tài nguyên.
* **Đề xuất:** Xem xét tách `Task` ra khỏi vòng đời (consistency boundary) của `Batch` trong ngữ cảnh Assignment. Assignment Service quan tâm đến trạng thái của **Batch** nhiều hơn là từng Task lẻ. Chỉ load Tasks khi thực sự cần (lazy loading hoặc tách query).

#### 🟡 Vấn đề 6: Xử lý Partial Completion (Trường hợp tái gán)

* **Hiện trạng:** Có method `requeue()`.
* **Phản biện:** Tài liệu chưa làm rõ điều gì xảy ra nếu Labeler A làm được 50% batch rồi bỏ cuộc (timeout/unlock).
* Labeler B nhận lại batch đó sẽ làm lại từ đầu (0%) hay làm tiếp từ 50%?
* Nếu làm tiếp, cơ chế tính tiền (`earning_amount`) xử lý thế nào? (Chia tiền cho A và B hay B hưởng hết?).


* **Đề xuất:** Cần bổ sung logic xử lý "Checkpoint" trong `Assignment` hoặc tách Batch thành các phần nhỏ hơn (Micro-batches) nếu chính sách là làm tiếp.

---

### 4. Khía Cạnh Vận Hành (Operational)

#### 🟢 Vấn đề 7: Thiếu chiến lược Idempotency cho Kafka Consumer

* **Hiện trạng:** `kafka_consumer.py` xử lý các event như `PrelabelCompleted`.
* **Phản biện:** Kafka đảm bảo *At-least-once delivery*. Message có thể đến 2 lần. Nếu không xử lý Idempotency, hệ thống sẽ tạo ra 2 Batch trùng nhau.
* **Đề xuất:**
* Bảng `batches` cần có constraint `UNIQUE(source_item_id)` hoặc dùng một bảng `idempotency_log` để kiểm tra trước khi xử lý message.



#### 🟢 Vấn đề 8: Database Transaction Boundary

* **Hiện trạng:** Chưa rõ ràng việc Dispatch Domain Events (`BatchAssigned`, `BatchLocked`) xảy ra *trong* hay *sau* DB transaction.
* **Phản biện:**
* Nếu dispatch *sau* transaction và transaction commit thành công nhưng dispatch lỗi -> Mất event (Inconsistency).
* Nếu dispatch *trong* transaction -> Kafka chậm làm DB transaction bị treo.


* **Đề xuất:** Áp dụng **Transactional Outbox Pattern**. Lưu event vào bảng `outbox` cùng transaction với business data, sau đó có một process riêng (CDC hoặc Polling) đẩy từ bảng `outbox` sang Kafka.

---

### 5. Tổng Kết & Checklist Điều Chỉnh

Để bản kế hoạch này trở nên khả thi (production-ready), bạn nên cân nhắc điều chỉnh theo thứ tự ưu tiên sau:

1. **High Priority:** Loại bỏ call REST synchronous sang User Profile. Chuyển sang cơ chế Event-driven replication.
2. **High Priority:** Xác định rõ chiến lược Fan-out (Push vs Pull) để tránh trải nghiệm UX tồi tệ do Race condition.
3. **Medium Priority:** Loại bỏ dữ liệu content (`prelabel_text`) khỏi schema của Assignment Service.
4. **Medium Priority:** Bổ sung thiết kế Transactional Outbox Pattern cho việc gửi Event.
5. **Low Priority:** Cải thiện cơ chế Lock Expiry bằng Redis/Delayed Queue thay vì thuần Cron Job.

**Đánh giá chung:** 7.5/10. Kiến trúc nền tảng tốt, nhưng cần tinh chỉnh về mặt Distributed System patterns để đảm bảo Scalability và Resilience.