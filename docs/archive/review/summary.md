Đây là tài liệu phân tích phương pháp luận tư duy thiết kế (Design Thinking Methodology) được đúc kết từ quá trình xây dựng **Assignment Service**. Tài liệu này đóng vai trò là "Khuôn mẫu Kiến trúc" (Architectural Blueprint) để áp dụng cho việc thiết kế các microservice phức tạp khác trong tương lai.

---

# ARCHITECTURAL DESIGN FRAMEWORK

**Phương Pháp Luận Thiết Kế Microservices: Bài Học Từ Assignment Service**

**Phiên bản:** 1.0
**Mục đích:** Chuẩn hóa quy trình tư duy, phân tích đánh đổi (trade-off) và ra quyết định kỹ thuật khi thiết kế hệ thống phân tán.

---

## 1. Tư Duy Chiến Lược (Strategic Design)

Bước đầu tiên không phải là vẽ DB hay chọn công nghệ, mà là xác định vị thế của Service.

### 1.1 Xác định Bounded Context & Loại Domain

* **Câu hỏi cốt lõi:** Service này giải quyết vấn đề gì? Nó là Core (lõi), Supporting (bổ trợ) hay Generic (phổ thông)?
* **Case Study (Assignment Service):**
* *Quyết định:* Xác định đây là **Core Domain**.
* *Lý do:* Logic gán việc, tính toán priority, quản lý lock là lợi thế cạnh tranh của platform. Nó phức tạp và thay đổi thường xuyên.
* *Hệ quả thiết kế:* Sử dụng **DDD (Domain-Driven Design)** đầy đủ (Aggregates, Value Objects). Nếu chỉ là CRUD service (như User Management), ta sẽ dùng mô hình đơn giản hơn (Transaction Script).



### 1.2 Xác định Mô Hình Tương Tác (Integration Style)

* **Vấn đề:** Các service nói chuyện với nhau thế nào?
* **Quyết định:** Chuyển từ **Synchronous (REST)** sang **Asynchronous (Event-Driven)** và **Data Replication**.
* *Bối cảnh:* Assignment Service cần dữ liệu Skill của Labeler để chia việc. Ban đầu định gọi API sang User Profile Service.
* *Phân tích Đánh đổi (Trade-off):*
* **REST (Sync):** Dễ code, dữ liệu tươi mới. **Nhưng:** Coupling chặt, độ trễ cao (Network hop), User Profile chết thì Assignment chết theo.
* **Event Replication (Async):** Phức tạp (phải lưu data local), dữ liệu có thể cũ (vài giây). **Nhưng:** Service tự chủ hoàn toàn (Autonomous), tốc độ cực nhanh (query local DB).


* *Kết luận:* Với Core Service cần hiệu năng cao, **Autonomy (Tính tự chủ)** là ưu tiên số 1. Chọn Event Replication.



---

## 2. Tư Duy Chiến Thuật (Tactical Design)

Thiết kế cấu trúc bên trong của Service.

### 2.1 Xác định Aggregate Boundary (Phạm vi nhất quán)

* **Vấn đề:** Aggregate nên lớn đến mức nào?
* **Case Study:** Ban đầu, `Batch` chứa danh sách `Tasks`.
* *Phân tích:* Một Batch có thể có 500 Tasks. Mỗi lần load Batch để `lock` hoặc `claim` (thao tác ghi nhẹ), ta phải load cả 500 tasks (dữ liệu nặng) lên RAM.
* *Quyết định:* **Tách Tasks ra khỏi Batch Aggregate**. Batch chỉ giữ `task_count`.
* *Nguyên lý:* **"Design Small Aggregates"**. Aggregate chỉ chứa những dữ liệu cần bảo vệ tính nhất quán Transactional ngay lập tức. Dữ liệu chi tiết có thể load lazy (CQRS).



### 2.2 Chiến Lược Dữ Liệu: Read vs. Write Optimization

* **Vấn đề:** Làm sao để query tìm việc (`GET /pool`) cực nhanh khi có hàng triệu bản ghi?
* **Quyết định:** Chuyển từ **Query-time Calculation** sang **Pre-calculation (Write-time)**.
* *Phương án cũ:* Khi User query, DB mới chạy lệnh tìm `WHERE batch.skills IN user.skills`. (Tối ưu Ghi, chậm Đọc).
* *Phương án mới (ADR-002):* Khi tạo Batch, tính toán luôn ai được làm và lưu vào bảng `BatchEligibleLabeler`. Khi User query, chỉ cần `SELECT ... JOIN`. (Tối ưu Đọc, chậm Ghi).
* *Lý do:* Tỷ lệ Đọc/Ghi là 100/1. Hy sinh tốc độ ghi để đạt trải nghiệm người dùng tối đa khi đọc.



---

## 3. Tư Duy Về Tính Nhất Quán (Consistency & Resilience)

Làm việc trong môi trường phân tán (Distributed System) nơi mạng có thể đứt và DB có thể treo.

### 3.1 Pattern: Transactional Outbox

* **Vấn đề:** "Dual Write Problem". Lưu vào DB thành công nhưng bắn Kafka thất bại (hoặc ngược lại).
* **Quyết định:** Sử dụng **Transactional Outbox**.
* *Cơ chế:* Lưu event vào bảng `outbox` trong cùng transaction với dữ liệu nghiệp vụ. Một process riêng sẽ đọc `outbox` và đẩy sang Kafka.
* *Lợi ích:* Đảm bảo **At-least-once delivery**. Không bao giờ mất dữ liệu.
* *Đánh đổi:* Phải viết thêm code cho Outbox Relay, chấp nhận độ trễ vài giây để event sang consumer.



### 3.2 Idempotency (Tính lũy đẳng)

* **Vấn đề:** Kafka có thể gửi 1 message 2 lần (Retry).
* **Quyết định:** Dùng **Database Constraint (`UNIQUE`)** làm chốt chặn cuối cùng.
* *Phân tích:* Code check logic (`if exists return`) không an toàn trong môi trường concurrency. Constraint ở tầng DB là an toàn nhất.
* *Lưu ý:* Phải bắt lỗi `IntegrityError` và **ACK** message (coi như thành công) để tránh Kafka retry vô hạn (Poison Pill).



### 3.3 Cơ chế Safety Net (Lưới an toàn)

* **Vấn đề:** Dùng Redis TTL để auto-expire lock. Nhưng Redis Pub/Sub là "Fire-and-Forget", nếu Service down đúng lúc Redis bắn event expired thì sao?
* **Quyết định:** Chấp nhận rủi ro nhưng có **Scheduler Backup**.
* *Tư duy:* Không cố gắng làm hệ thống hoàn hảo 100% (chi phí quá cao). Chấp nhận lỗi Redis event (rất hiếm), và dùng một Job chạy định kỳ 5 phút để quét dọn những gì còn sót lại. Đây là tư duy **"Pragmatic Architecture" (Kiến trúc thực dụng)**.



---

## 4. Tư Duy Về Trải Nghiệm Người Dùng (UX) & Concurrency

Kỹ thuật phải phục vụ con người.

### 4.1 Race Condition & UX

* **Vấn đề:** Gửi thông báo cho 3 người, người đầu tiên bấm nhận, 2 người sau bấm bị lỗi "Đã có người nhận".
* **Quyết định:** Chuyển từ mô hình **Push (Fan-out Offer)** sang **Pull (Pool Claim)**.
* *Lý do:* Tránh tạo cảm giác tiêu cực cho người dùng. Thay vì "Mời bạn làm" (tạo kỳ vọng được làm), ta chuyển thành "Có việc trên sàn" (tạo tâm lý cạnh tranh công bằng - First come first served).
* *Bài học:* Kiến trúc hệ thống ảnh hưởng trực tiếp đến tâm lý người dùng.



---

## 5. Tư Duy Về Tài Liệu Hóa (Documentation Strategy)

Cách trình bày quyết định để Team hiểu và làm theo.

### 5.1 Kết hợp C4 Model và 4+1 Views

* **Vấn đề:** Cấu trúc tài liệu thế nào để không bị lặp lại?
* **Giải pháp:** Phân chia rõ vai trò:
* **C4 Model (Context, Container, Component):** Dùng để mô tả **"Cái gì" (Static Structure)**. Giúp Dev mới nhìn vào biết source code nằm đâu, kết nối ra sao.
* **4+1 Views (Logical, Process, Scenario):** Dùng để mô tả **"Như thế nào" (Dynamic Behavior)**.
* *Logical:* Không vẽ lại component. Vẽ ERD/Class Diagram để hiểu data.
* *Process:* Vẽ Sequence Diagram để hiểu luồng chạy.




* **Bài học:** Đừng copy-paste danh sách component từ C4 sang Logical View. Hãy map chúng với nhau.

### 5.2 Architecture Decision Records (ADRs)

* **Vấn đề:** Tại sao lại chọn Redis thay vì Memcached? Tại sao tách bảng? 6 tháng sau không ai nhớ.
* **Giải pháp:** Viết ADR.
* *Cấu trúc:* Bối cảnh -> Vấn đề -> Quyết định -> Hệ quả (Tốt/Xấu).
* *Giá trị:* ADR là tài sản quan trọng nhất để bảo vệ kiến trúc khỏi sự xói mòn (Architecture Erosion) theo thời gian.



---

## 6. Checklist: 10 Câu Hỏi "Challenge" Khi Design Service Mới

Trước khi chốt thiết kế, hãy tự hỏi:

1. **Autonomy:** Nếu các service xung quanh chết hết, service này có hoạt động được (một phần) không?
2. **Coupling:** Nếu thay đổi cấu trúc data ở Service A, Service B có phải sửa code không?
3. **Data Volume:** Giải pháp này có chạy ổn với 1 triệu hay 10 triệu bản ghi không? (Vấn đề Indexing & Pagination).
4. **Concurrency:** Điều gì xảy ra nếu 100 người cùng bấm nút này 1 lúc? (Locking strategy).
5. **Failure:** Nếu đang chạy thì điện mất/process crash, dữ liệu có bị sai lệch không? (Transaction boundary).
6. **UX Latency:** User có phải chờ quá 200ms cho thao tác chính không? (Read/Write optimization).
7. **Observability:** Khi có lỗi, làm sao biết lỗi ở đâu? (Tracing, Correlation ID).
8. **Idempotency:** Nếu retry request này 10 lần, kết quả có bị sai không?
9. **Scale:** Service này sẽ nghẽn ở đâu trước? (DB, CPU, Network?).
10. **Trade-off:** Mình đang hy sinh cái gì để đổi lấy tính năng này? Sự hy sinh đó có đáng không?

---

*Tài liệu này được biên soạn dựa trên quá trình thiết kế Assignment Service v0.2, dùng làm chuẩn mực cho đội ngũ Architecture và Senior Engineering.*