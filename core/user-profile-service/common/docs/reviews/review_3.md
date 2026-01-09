Ngoài thư viện `common` (đóng vai trò là **Infrastructure Layer** - lo việc kết nối DB, Kafka, Logging...), với đặc thù của một hệ thống **AI Data Labeling Platform** (xử lý dữ liệu đa phương tiện, tích hợp AI, payment), bạn nên cân nhắc tách thêm các package chuyên biệt sau đây.

Việc tách ra giúp giảm kích thước Docker Image (không phải service nào cũng cần cài thư viện xử lý ảnh nặng nề) và quản lý version tốt hơn.

---

### 1. `adlp-storage` (File & Object Storage Wrapper)

Trong Data Labeling, việc tương tác với S3/MinIO/GCS là cốt lõi. Không nên để code `boto3` rải rác.

* **Mục đích:** Abstraction layer cho việc upload, download, generate presigned URL.
* **Thành phần:**
* `StorageClient`: Interface chung (Upload, Download, Delete, List).
* `S3Provider`: Implement dùng `boto3`.
* `MinIOProvider`: Implement dùng cho local dev.
* `AzureBlobProvider`: Nếu sau này mở rộng sang Azure.


* **Lợi ích:** Service không cần biết đang dùng AWS S3 thật hay MinIO giả lập. Chỉ cần gọi `storage.generate_presigned_url(key)`.

### 2. `adlp-media` (Media Processing Utilities)

Xử lý ảnh, video, audio là nghiệp vụ nặng và cần thư viện đặc thù (OpenCV, FFmpeg, Pillow, Pydub).

* **Mục đích:** Các hàm tiện ích để xử lý file media trước khi đưa vào tool gán nhãn hoặc AI model.
* **Thành phần:**
* `ImageUtils`: Resize, crop, convert format, validate kích thước/độ phân giải, tạo thumbnail.
* `VideoUtils`: Trích xuất frame từ video (keyframe extraction), lấy thông tin metadata (fps, duration).
* `AudioUtils`: Convert wav/mp3, cắt segment, chuẩn hóa sample rate (cho Speech-to-Text).


* **Lý do tách riêng:** Các thư viện như `opencv-python-headless` hay `ffmpeg` rất nặng. Chỉ service nào cần (như Pre-labeling, Import Service) mới cài package này.

### 3. `adlp-ml-client` (AI Model Connector)

Assignment Service hoặc Pre-labeling Service sẽ cần gọi sang các AI Model Server (Triton Inference Server, TorchServe, hoặc API Python riêng).

* **Mục đích:** Chuẩn hóa cách gọi AI Model.
* **Thành phần:**
* `TritonClient`: Wrapper gRPC để gọi NVIDIA Triton Server (tối ưu hiệu năng).
* `ModelRegistryClient`: Client để hỏi xem model nào đang active, version bao nhiêu.
* `InferenceDTOs`: Các class Pydantic định nghĩa input/output chuẩn của model (tránh việc gửi JSON lộn xộn).



### 4. `adlp-test-utils` (Testing Framework)

Để các microservices có cách viết test thống nhất.

* **Mục đích:** Chia sẻ các fixture và mock object cho Pytest.
* **Thành phần:**
* `KafkaMock`: Giả lập Kafka producer/consumer trong memory (không cần dựng Kafka thật khi chạy unit test).
* `PostgresContainer`: Wrapper quanh `testcontainers` để tự động dựng DB Docker khi chạy Integration Test.
* `Factories`: Dùng `factory_boy` để tạo dữ liệu giả (Fake User, Fake Batch) chuẩn hóa.



### 5. `adlp-contracts` (Schemas & Protocols)

Nếu hệ thống của bạn lớn và cần sự chặt chẽ tuyệt đối về giao tiếp.

* **Mục đích:** Chứa định nghĩa **Protobuf** (nếu dùng gRPC) hoặc **Avro Schemas** (nếu dùng Kafka Schema Registry).
* **Thành phần:**
* Chỉ chứa file `.proto` hoặc `.avsc` và code Python được generate ra từ đó.
* Không chứa logic, chỉ chứa Data Structure.


* **Lợi ích:** Đảm bảo Service A và Service B luôn nói cùng một ngôn ngữ. Nếu Service A đổi cấu trúc event, Service B sẽ biết ngay lúc compile/install.

---

### Tổng kết: Khi nào nên tách Package mới?

Sử dụng ma trận quyết định sau:

| Tiêu chí | Gộp vào `common` | Tách ra package riêng (`adlp-xxx`) |
| --- | --- | --- |
| **Mức độ phổ biến** | 90% service đều dùng (VD: Logging, Config, Auth) | Chỉ 2-3 service dùng (VD: Xử lý ảnh, ML Client) |
| **Dependencies** | Nhẹ, thuần Python (VD: Pydantic, Structlog) | Nặng, phụ thuộc OS (VD: OpenCV, Numpy, Boto3) |
| **Tần suất thay đổi** | Ít thay đổi (Stable) | Thay đổi thường xuyên theo nghiệp vụ |
| **Logic** | Logic hạ tầng (Infrastructure) | Logic nghiệp vụ đặc thù (Domain specific) |

**Lời khuyên cho giai đoạn đầu:**

1. Bắt đầu với **`common`** (như đã thiết kế).
2. Nên tách ngay **`adlp-media`** (vì nó nặng).
3. Các cái khác (Storage, ML Client) có thể để tạm trong code của service, khi nào thấy code lặp lại ở service thứ 2 thì mới refactor tách ra thành package. Đây là nguyên tắc **"Rule of Three"** trong Refactoring.