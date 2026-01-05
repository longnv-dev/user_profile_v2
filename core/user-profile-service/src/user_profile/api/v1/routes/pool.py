"""Pool routes - Available batches for labeler."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

router = APIRouter(prefix="/pool")


# Response schemas
class PoolBatchItem(BaseModel):
    """Batch item in pool list."""

    batch_id: UUID
    name: str
    task_count: int
    completed_task_count: int
    priority_score: int
    quality_tier: str
    difficulty: str
    earning_amount: float
    earning_currency: str
    deadline: str | None


class PoolResponse(BaseModel):
    """Response for pool query."""

    labeler_id: UUID
    total_count: int
    batches: list[PoolBatchItem]


# Routes
@router.get("", response_model=PoolResponse)
async def get_pool(
    labeler_id: UUID = Query(..., description="Labeler ID to get pool for"),
    limit: int = Query(default=50, ge=1, le=100),
) -> PoolResponse:
    """Get available batches for a labeler.

    Returns pre-routed batches that match labeler's skills and capacity.

    TODO: Wire with actual query handler.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented - wire handlers",
    )
