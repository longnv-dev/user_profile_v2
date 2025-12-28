# features/labeler/domain/value_objects/profile.py
from typing import Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field, ConfigDict, HttpUrl
from uuid import UUID, uuid4

class Profile(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True  # Tự động xóa khoảng trắng thừa ở hai đầu chuỗi
    )

    id: UUID = Field(default_factory=uuid4, description="Mã định danh")
    full_name: str = Field(..., min_length=1, description="Họ và tên đầy đủ")
    bio: Optional[str] = Field(None, max_length=500, description="Tiểu sử ngắn gọn")

    # Sử dụng HttpUrl để đảm bảo avatar_url là định dạng URL hợp lệ
    avatar_url: Optional[str] = Field(None, description="Signed URL dẫn đến ảnh đại diện")

    # ISO 3166-1 alpha-2 yêu cầu đúng 2 ký tự (ví dụ: VN, US)
    country: str = Field(
        ...,
        min_length=2,
        max_length=2,
        pattern=r"^[A-Z]{2}$",
        description="Mã quốc gia theo chuẩn ISO 3166-1 alpha-2"
    )

    language: str = Field(default="en", description="Ngôn ngữ giao diện ưu tiên")

    # IANA timezone (ví dụ: Asia/Ho_Chi_Minh)
    timezone: str = Field(default="UTC", description="Múi giờ theo chuẩn IANA")

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def update_timestamp(self):
        """Cập nhật thời gian updated_at khi có thay đổi"""
        self.updated_at = datetime.now(timezone.utc)