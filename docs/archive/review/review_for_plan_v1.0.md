**Assignment Service Implementation Plan v1.1** này là một bước tiến rất vững chắc từ tài liệu kiến trúc. Bạn đã chi tiết hóa các công việc cần làm, cập nhật cấu trúc thư mục, định nghĩa rõ ràng Schema DB và API.

Tuy nhiên, để đảm bảo quá trình implementation diễn ra suôn sẻ và không gặp "bất ngờ" vào phút chót, tôi có một số **phản biện và góp ý (Review & Critique)** như sau:

---

### 1. Phản Biện Về Cấu Trúc & Thành Phần (Structure & Components)

#### 🔴 Vấn đề 1: Thư mục `core/assignment-service` (Project Structure)

* **Nhận xét:** Bạn đang đặt code trong `core/assignment-service`.
* **Rủi ro:** Điều này gợi ý một cấu trúc **Monorepo** (nhiều service trong 1 repo git).
* Nếu đúng là Monorepo: Bạn cần công cụ quản lý build (như Nx, Pants, hoặc Bazel) hoặc quy định rõ ràng về việc `common` lib được import thế nào (local path hay pypi package).
* Nếu là Polyrepo (mỗi service 1 repo): Cấu trúc này hơi thừa cấp `core/`.


* **Đề xuất:** Làm rõ chiến lược Repo. Nếu là Polyrepo, root folder nên là `assignment-service/`.

#### 🟠 Vấn đề 2: `adlp-common` Versioning

* **Nhận xét:** Bạn yêu cầu `v0.3.0+`.
* **Rủi ro:** `common` lib đang trong giai đoạn phát triển nóng. Việc hardcode version có thể gây block dev nếu `common` chưa release kịp tính năng mới (ví dụ Telemetry).
* **Đề xuất:** Trong giai đoạn đầu (Phase 1-2), nên dùng **Git Submodule** hoặc **Editable Install** (`pip install -e ../common`) để dev nhanh, sau đó mới đóng gói version.

---

### 2. Phản Biện Về Database & Hiệu Năng (DB & Performance)

#### 🟡 Vấn đề 3: Bảng `batch_eligible_labelers` (Write Amplification)

* **Hiện trạng:** Bảng này dùng để Pre-routing (ADR-002).
* **Phân tích:**
* Primary Key là `(batch_id, labeler_id)`.
* Index: `idx_eligible_labeler` và `idx_eligible_batch`.
* **Vấn đề:** Khi `batch_id` là PK (hoặc phần đầu của PK), Postgres đã tự động đánh index cho nó. Việc tạo thêm `idx_eligible_batch` là dư thừa (Redundant Index), gây tốn dung lượng và chậm tốc độ ghi mà không giúp ích gì cho query `WHERE batch_id = ...`.


* **Đề xuất:** Xóa `CREATE INDEX idx_eligible_batch`. Chỉ giữ `idx_eligible_labeler` (vì labeler_id nằm sau trong PK composite).

#### 🟡 Vấn đề 4: `Batch.required_skills` và GIN Index

* **Hiện trạng:** Bạn vẫn giữ `required_skills TEXT[]` và `idx_batches_skills (GIN)`.
* **Câu hỏi:** Nếu đã dùng `batch_eligible_labelers` để query Pool (Pre-routed), tại sao vẫn cần GIN Index này?
* **Phân tích:** GIN index rất nặng và tốn CPU khi update. Nếu chỉ để "Legacy filtering" hoặc "Analytics" thì không nên đánh index trên bảng transaction chính (`batches`).
* **Đề xuất:** Xóa GIN Index này nếu không dùng cho luồng query chính (Hot path). Analytics nên query trên Read Replica hoặc Data Warehouse.

---

### 3. Phản Biện Về Logic Nghiệp Vụ (Business Logic)

#### 🔴 Vấn đề 5: Thiếu Logic "Re-routing" khi Profile thay đổi

* **Hiện trạng:** Plan có đề cập `LabelerProfileHandler` xử lý `SkillVerified`.
* **Lỗ hổng:** Khi Labeler có skill mới, họ có được làm các batch cũ (đang QUEUED) không?
* Nếu có: Cần logic để insert bổ sung vào `batch_eligible_labelers`.
* Nếu không (chỉ batch mới): Cần ghi rõ trong document. (ADR-002 v0.2 đã chọn cách này, nhưng Plan v1.1 cần confirm lại để Dev không quên).



#### 🟠 Vấn đề 6: Lock Expiry Handler vs Scheduler

* **Hiện trạng:** Phase 4 có `LockExpiryHandler` (Redis notification) và Phase 6 có `Safety Net scheduler`.
* **Rủi ro:** Cả 2 cùng chạy -> Race condition.
* Redis báo expired -> Handler chạy `UnlockBatch`.
* Cùng lúc đó Scheduler quét thấy hết hạn -> Chạy `UnlockBatch`.


* **Đề xuất:** Implement cơ chế **Idempotency** cho `UnlockBatch` (hoặc dùng Optimistic Locking `version` column) để đảm bảo Batch chỉ được unlock 1 lần duy nhất, tránh update chồng chéo hoặc bắn 2 event `BatchUnlocked`.

---

### 4. Đánh Giá Chi Tiết Từng Phase

| Phase | Đánh giá | Ghi chú |
| --- | --- | --- |
| **Phase 1** | ✅ Tốt | OpenTelemetry setup sớm là rất tốt. |
| **Phase 2** | ✅ Tốt | Đầy đủ Value Objects. |
| **Phase 3** | ⚠️ Cần sửa | Schema DB cần tối ưu index như đã phân tích (Vấn đề 3 & 4). |
| **Phase 4** | ⚠️ Cần bổ sung | Thiếu Use Case **Re-routing** (hoặc quyết định bỏ qua nó). Bổ sung Idempotency cho Unlock. |
| **Phase 5** | ✅ Tốt | Rate Limiting middleware là cần thiết để bảo vệ `/pool` endpoint. |
| **Phase 6** | ✅ Tốt | Tách entrypoints rõ ràng. |

---

### 5. Kết Luận & Hành Động Tiếp Theo

Bản kế hoạch này **đủ tốt để bắt đầu (Good to go)**, nhưng cần lưu ý 3 điều chỉnh nhỏ trước khi code:

1. **DB Optimization:** Review lại index của `batch_eligible_labelers` và `batches`.
2. **Concurrency Control:** Đảm bảo `UnlockBatch` command là idempotent.
3. **Project Structure:** Chốt lại là Monorepo hay Polyrepo để đặt thư mục cho đúng.

**Rating:** 9/10. Ready for Sprint 1.