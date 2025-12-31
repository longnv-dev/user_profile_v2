Dưới đây là phần review chi tiết cho phiên bản **ADLP-ARCH-ASD-v0.2**.

**Đánh giá tổng quan:**
Tài liệu đã có sự **lột xác** so với phiên bản kế hoạch trước đó. Bạn đã giải quyết triệt để các vấn đề về coupling (loại bỏ sync call), race condition (chuyển sang pool), và data consistency (transactional outbox). Cách xử lý mapping giữa C4 và 4+1 trong phiên bản này (mục 3.1 tập trung vào Data/Domain Model thay vì lặp lại component) là rất hợp lý và sạch sẽ.

Tuy nhiên, để đạt độ hoàn thiện **Production-Ready**, vẫn còn một số điểm "sạn" về logic nghiệp vụ và tính nhất quán giữa các biểu đồ cần được làm rõ.

---

### 1. Phản Biện Về Logic Nghiệp Vụ & Luồng Dữ Liệu

#### 🔴 Vấn đề 1: Bất nhất trong luồng thanh toán (Payment Flow)

* **Tại Diagram 2.1 (Context):** Đường mũi tên từ `Assignment Service` gửi `BatchSubmitted` trực tiếp đến `Wallet Service` (Payments).
* **Tại Note mục 5.2:** Ghi chú lại nói: *"BatchSubmitted → Quality Assurance Service... → QualityApproved → Wallet Service. Assignment Service does not interact directly with Wallet."*
* **Rủi ro:** Nếu code theo Diagram 2.1, Labeler sẽ được trả tiền ngay khi Submit mà chưa qua kiểm duyệt chất lượng. Đây là lỗi nghiêm trọng về quy trình (Business Process flaw).
* **Yêu cầu sửa đổi:** Cập nhật Diagram 2.1 để `Wallet Service` lắng nghe event từ `Quality Assurance Service` (hoặc `Labeling Service`), cắt bỏ đường nối trực tiếp từ Assignment sang Wallet.

#### 🟠 Vấn đề 2: Hiệu năng câu truy vấn "Pool" (Mục 3.2.2)

* **Logic:** `GET /v1/pool` sẽ tìm batch dựa trên: `status = 'QUEUED'` AND `required_skills` chứa trong `user_skills`.
* **Phân tích kỹ thuật:**
* `required_skills` trong DB đang để kiểu `TEXT[]` (Mảng).
* Khi số lượng batch lên tới hàng triệu, câu query dạng `WHERE status='QUEUED' AND required_skills <@ :user_skills` (Postgres array containment) có thể bị chậm nếu không đánh index đúng (GIN index).


* **Yêu cầu bổ sung:** Trong phần **Infrastructure Layer** hoặc **Physical View**, cần chỉ rõ chiến lược đánh Index cho cột `required_skills` (GIN Index) và `status` (B-Tree) hoặc Partitioning bảng `batches` theo `status` để đảm bảo API `/pool` luôn < 100ms.

#### 🟡 Vấn đề 3: Quy trình tái gán sau khi bị QA Reject (Scenario 3)

* **Hiện trạng:** Scenario 3 đề cập việc batch bị reject sẽ quay lại pool hoặc exclude labeler cũ.
* **Câu hỏi đặt ra:** Khi batch bị reject, trạng thái của nó chuyển về `QUEUED` hay một trạng thái đặc biệt như `REWORK`?
* Nếu về `QUEUED`: Labeler mới nhận batch sẽ thấy lịch sử làm bài cũ hay làm lại từ đầu?
* Nếu làm lại từ đầu: Lãng phí công sức cũ.
* Nếu làm tiếp: Cần logic merge dữ liệu cũ (vấn đề checkpoint).


* **Đề xuất:** Bổ sung trạng thái `REWORK` vào Enum `BatchStatus`. Quy định rõ trong ADR xem Labeler mới có được kế thừa kết quả của người cũ không.

---

### 2. Phản Biện Về Kiến Trúc & ADRs

#### ✅ ADR-003: Redis Expiry & Safety Net

* **Nhận xét:** Bạn đã chấp nhận rủi ro "Fire and Forget" và dùng Safety Net 5 phút. Đây là sự đánh đổi hợp lý (Pragmatic Trade-off).
* **Góp ý nhỏ:** Cần làm rõ khái niệm **"Lock"** ở đây là "Session Lock" (đang mở màn hình làm bài) hay "Assignment Ownership" (đã nhận việc).
* Thường thì: Assignment lưu trong Postgres (bền vững), Lock lưu trong Redis (ngắn hạn để tránh 2 người cùng sửa hoặc để timeout session).
* Logic hiện tại đang gộp chung: Hết TTL Redis -> Mất Assignment trong Postgres. Hãy chắc chắn đây đúng là điều Product Owner muốn (Labeler đang làm mà quên tương tác 4 tiếng là bị thu hồi bài luôn).



#### ✅ ADR-007: Simplified Batch Aggregate

* **Nhận xét:** Tách `Tasks` ra khỏi `Batch Aggregate` để tối ưu memory là chuẩn xác.
* **Góp ý:** Cần bổ sung logic **Data Consistency**. Khi `BatchCreator` tạo batch, nó insert vào bảng `batches` và `tasks` trong cùng 1 transaction. Điều này nên được ghi chú trong mục 3.2.1.

---

### 3. Review Chi Tiết Từng Phần

| Mục | Đánh giá | Ghi chú / Yêu cầu sửa đổi |
| --- | --- | --- |
| **1.4 Definitions** | Thiếu | Cần định nghĩa thêm **"Reservation"** (nếu có giữ chỗ trước khi claim) hoặc làm rõ sự khác biệt giữa **"Assigned"** và **"Locked"**. |
| **2.4 Level 4 Code** | ⚠️ Trống | Hiện tại mục này đang để trống. Nếu chưa cần thiết kế chi tiết class, hãy xóa mục này đi để tài liệu gọn gàng. |
| **3.1 Logical View** | ✅ Tốt | Entity `LabelerProfile` ở dạng Local Cache là thiết kế đúng đắn cho ADR-001. |
| **5.2 Event Pub** | ❌ Sai sót | `QualityApproved` được liệt kê trong Diagram 2.1 nhưng thiếu trong bảng 5.2 (dù nó do QA Service bắn, nhưng Assignment Service có cần nghe để update trạng thái thành `DONE` không?). |
| **5.3.4 Schema** | ⚠️ Thiếu | `BatchUnlocked` payload nên có thêm trường `completed_task_count` để phục vụ tính toán lại tiến độ khi người sau nhận. (Đã có, nhưng cần verify lại logic tính toán). |
| **7.2 Scalability** | ✅ Tốt | Postgres 18 + Redis Cluster là quá đủ cho 100k batches. |

---

### 4. Kết Luận & Hành Động Tiếp Theo

**Kết luận:**
Tài liệu ADLP-ARCH-ASD-v0.2 đã đạt **8.5/10**. Cấu trúc mạch lạc, giải quyết tốt các vấn đề phân tán (distributed system issues). Việc tách biệt C4 (Structure) và 4+1 (Domain/Behavior) đã hoạt động hiệu quả.

**Action Items để phê duyệt (Approval):**

1. **Sửa Diagram 2.1:** Ngắt kết nối trực tiếp Assignment -> Wallet.
2. **Làm rõ Indexing:** Thêm ghi chú về GIN Index cho `required_skills` trong Physical View để support ADR-002 (Pool-based).
3. **Xóa/Điền mục 2.4:** Không để section trống.
4. **Chốt logic Rework:** Xác định rõ trạng thái `REWORK` và cơ chế thừa kế dữ liệu khi batch bị reject.

Sau khi sửa 4 điểm trên, tài liệu này đủ điều kiện để chuyển sang giai đoạn **Implementation**.