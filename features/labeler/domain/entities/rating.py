# features/labeler/domain/value_objects/rating.py
from typing import List, Optional
from decimal import Decimal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID, uuid4

class RatingHistory(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(default_factory=uuid4, description="Mã định danh")
    date: datetime = Field(default_factory=datetime.now)
    score: float = Field(..., description="Rating score tại thời điểm ghi nhận")

class Rating(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(default_factory=uuid4, description="Mã định danh")
    current: int = Field(
        default=0, 
        ge=0, 
        le=3000, 
        description="Rating hiện tại của labeler (0-3000)"
    )
    history: List[RatingHistory] = Field(
        default_factory=list, 
        description="Lịch sử thay đổi rating"
    )
    total_batches_completed: int = Field(
        default=0, 
        ge=0, 
        description="Tổng số batch đã hoàn thành"
    )
    average_quality_score: Decimal = Field(
        default=Decimal('0.0'), 
        ge=Decimal('0.0'), 
        le=Decimal('1.0'),
        description="Điểm chất lượng trung bình (0.0-1.0)"
    )