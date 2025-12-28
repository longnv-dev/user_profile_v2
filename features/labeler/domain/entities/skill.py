# features/labeler/domain/entities/skill.py
from uuid import UUID, uuid4
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

from ..value_objects.skill_type import SkillType
from ..value_objects.proficiency import Proficiency

class Skill(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    # Các trường bắt buộc khi khởi tạo
    id: UUID = Field(default_factory=uuid4)
    skill_type: SkillType
    value: str
    proficiency: Proficiency

    # Các trường có giá trị mặc định
    verified: bool = Field(default=False)
    verified_by: Optional[UUID] = None
    verified_at: Optional[datetime] = None

    def verify(self, verifier_id: UUID) -> None:
        """
        Logic nghiệp vụ để xác thực skill.
        """
        self.verified = True
        self.verified_by = verifier_id
        # Sử dụng timezone-aware datetime theo chuẩn mới
        self.verified_at = datetime.now(timezone.utc)