# features/labeler/domain/entities/certification.py
from uuid import UUID, uuid4
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, model_validator

from .skill import Skill


class Certification(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(default_factory=uuid4, description="Mã định danh chứng chỉ")
    skill: Skill = Field(..., description="Kỹ năng được chứng nhận")
    issued_by: str = Field(..., description="Tên đơn vị cấp (Platform Admin, External Provider, v.v.)")
    evidence_url: Optional[str] = Field(None, description="Đường dẫn minh chứng hoặc file chứng chỉ")

    issued_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Thời điểm cấp chứng chỉ"
    )
    expires_at: Optional[datetime] = Field(
        None,
        description="Thời điểm hết hạn (nếu có)"
    )

    @model_validator(mode='after')
    def validate_dates(self) -> 'Certification':
        """
        Kiểm tra logic nghiệp vụ: Ngày hết hạn phải sau ngày cấp.
        """
        if self.expires_at and self.expires_at <= self.issued_at:
            raise ValueError("Ngày hết hạn (expires_at) phải sau ngày cấp (issued_at)")
        return self

    @property
    def is_expired(self) -> bool:
        """
        Kiểm tra xem chứng chỉ đã hết hạn chưa.
        """
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) > self.expires_at